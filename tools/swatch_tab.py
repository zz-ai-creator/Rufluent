"""Check SwatchPicker tab stops, mode switching and selection against offline Chromium."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from PIL import Image, ImageChops


ACTIONS = [
    "start", "Tab", "Tab", "ArrowRight", "ArrowDown", "ArrowLeft", "ArrowUp", "End", "Home",
    "Space", "Tab", "Tab", "Enter", "Tab", "Shift+Tab", "Shift+Tab", "Shift+Tab", "Shift+Tab",
    [70, 86], "down", "up", [102, 86], "down", "up", [134, 86], "down", "up", [450, 400],
    "Tab", "Tab", "Enter", "Shift+Tab", "Shift+Tab", "ArrowLeft", "Space", "Tab", "Tab",
    "Space", "Shift+Tab", "Shift+Tab", "Shift+Tab", "ArrowDown", "Shift+Tab", "Shift+Tab",
]


def read_reference(reference, theme, scale):
    key = f"{theme}-{scale}"
    web = json.loads((reference / f"{key}.json").read_bytes())
    assert web["version"] == "9.75.0" and web["scenario"] == "swatch-tab"
    assert web["theme"] == theme and web["scale"] == scale and web["blocked"] == []
    states = web["states"]
    store = reference / "frames"
    samples = [json.loads(line) for line in (store / "attempts.jsonl").read_bytes().splitlines()]
    attempts = {row["sample"]: row for row in samples}
    assert len(attempts) == len(samples) == 4 * len(ACTIONS)
    assert [s["action"] for s in states] == ACTIONS
    assert [s["focus"] for s in states[10:18]] == [
        "Blue", "Gold", "Gold", "After", "Gold", "Blue", "Red", "Before",
    ]
    assert all(s["focus"] == "Red" for s in states[2:10])
    assert states[8]["keys"] == "Keys RDLUEH." and states[-1]["keys"] == "Keys RDLUEHD."
    assert states[20]["history"] == states[23]["history"] == "History [Red][Gold][Blue]."
    assert states[26]["history"] == "History [Red][Gold][Blue][Gold]."
    assert states[-1]["history"] == "History [Red][Gold][Blue][Gold][Blue]."
    assert [s["focus"] for s in states[31:36]] == ["After", "Gold", "Blue", "Blue", "After"]
    assert [s["focus"] for s in states[38:]] == ["After", "Gold", "Blue", "Blue", "Red", "Before"]
    for i, state in enumerate(states):
        assert state["mode"] == ("Mode arrow." if 30 <= i < 37 else "Mode tab.")
        focused = [n["name"] for n in state["ax"] if n["attrs"].get("focused")]
        assert focused == ([state["focus"]] if state["focus"] else [])
        radios = [n for n in state["ax"] if n["role"] == "radio"]
        assert [n["name"] for n in radios] == ["Red", "Blue", "Mint", "Gold"]
        assert [n["attrs"].get("disabled", False) for n in radios] == [False, False, True, False]
        assert [n["attrs"]["checked"] for n in radios] == [
            b["checked"] for b in state["boxes"] if b["cls"] == "fui-ColorSwatch"
        ]
        digest = hashlib.sha256((reference / f"{key}-{i}.png").read_bytes()).hexdigest()
        assert state["hashes"] == [digest] * 5
        row = attempts[f"{key}-{i}.png"]
        assert row["scale"] == scale and row["hashes"] == state["hashes"]
        assert hashlib.sha256((store / f"{digest}.png").read_bytes()).hexdigest() == digest
    return states


def scenario(out, key):
    steps = []
    for i, action in enumerate(ACTIONS):
        if isinstance(action, list):
            steps.append({"pointerMove": action})
        elif action in ("down", "up"):
            point = ACTIONS[i - (1 if action == "down" else 2)]
            steps.append({"pointerDown" if action == "down" else "pointerUp": point})
        elif i:
            steps.append({"key": action})
        steps.extend([{"advanceMs": 32}, {"tree": True},
                      {"screenshot": (out / f"{key}-{i}.png").as_posix()}])
    path = out / f"{key}.json"
    path.write_text(json.dumps(steps, indent=2))
    return str(path)


def edges(box):
    return box["x"], box["y"], box["x"] + box["width"], box["y"] + box["height"]


def compare(out, reference, report, key, scale, states, steps):
    trees = [s["elements"] for s in steps if s["action"] == "tree"]
    assert len(trees) == len(states) and len(steps) == len(ACTIONS) * 4 - 1
    identities = {}
    metrics = report["cases"][key] = dict(steps=len(steps), maxEdge=0, boxes=0, frames=[])
    for i, (state, nodes) in enumerate(zip(states, trees, strict=True)):
        def check(name, actual, expected):
            if actual != expected:
                report["issues"].append([key, i, name, actual, expected])

        shot = f"{key}-{i}.png"
        with Image.open(reference / shot) as web_image, Image.open(out / shot) as native_image:
            assert web_image.size == native_image.size == (480 * scale, 520 * scale)
            r, g, b = ImageChops.difference(web_image.convert("RGB"), native_image.convert("RGB")).split()
        diff = ImageChops.lighter(ImageChops.lighter(r, g), b)
        regions = {"viewport": diff}
        frame = {}
        metrics["frames"].append(frame)
        for label, field in (("History ", "history"), ("Mode ", "mode"), ("Keys ", "keys")):
            check(field, [n["label"] for n in nodes if (n["label"] or "").startswith(label)], [state[field]])
        check("focus", [n["label"] for n in nodes if n.get("focused")],
              [state["focus"]] if state["focus"] else [])
        for role, cls in (("Button", None), ("RadioGroup", "fui-SwatchPicker"), ("Radio", "fui-ColorSwatch")):
            native = sorted((n for n in nodes if n["role"] == role),
                            key=lambda n: (n["layoutBounds"]["y"], n["layoutBounds"]["x"]))
            web = [n for n in state["ax"] if n["role"] == role.lower()]
            check(role + " names", [n["label"] for n in native], [n["name"] for n in web])
            ids = [n["id"] for n in native]
            check(role + " identity", ids, identities.setdefault(role, ids))
            check(role + " visibility", [n["accessibilityHidden"] for n in native], [False] * len(web))
            for flag in ("focused", "disabled"):
                check(role + " " + flag, [n[flag] for n in native], [n["attrs"].get(flag, False) for n in web])
            if not cls:
                continue
            if role == "Radio":
                check("checked", [n["checked"] for n in native], [n["attrs"]["checked"] == "true" for n in web])
            boxes = [b for b in state["boxes"] if b["cls"] == cls]
            check(cls, len(native), len(boxes))
            for j, (node, box) in enumerate(zip(native, boxes)):
                name = f"{j}-{cls}"
                error = max(abs(a - b) for a, b in zip(edges(node["layoutBounds"]), edges(box)))
                metrics["boxes"] += 1
                metrics["maxEdge"] = max(error, metrics["maxEdge"])
                if error > 1:
                    report["issues"].append([key, i, name, "geometry", error])
                region = regions[name] = diff.crop(tuple(round(n * scale) for n in edges(box)))
                if role == "Radio" and not web[j]["attrs"].get("disabled"):
                    check(name + " center", region.getpixel((region.width // 2, region.height // 2)), 0)
        for name, region in regions.items():
            over = sum(region.histogram()[9:])
            frame[name] = [over, region.getextrema()[1]]
            if over > 0.01 * region.width * region.height:
                report["issues"].append([key, i, name, "pixels", over])
    (out / "report.json").write_text(json.dumps(report, indent=2))
    print(key, metrics["steps"], metrics["maxEdge"], len(report["issues"]), flush=True)


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions")
    cli, renderer, reference = map(Path, sys.argv[1:])
    parent = Path("target/rust")
    parent.mkdir(parents=True, exist_ok=True)
    out = Path(tempfile.mkdtemp(dir=parent, prefix="swatch-tab-")).resolve()
    print(out, flush=True)
    report = {"cli": hashlib.sha256(cli.read_bytes()).hexdigest(), "cases": {}, "issues": []}
    jobs, references = [], {}
    for theme in ("light", "dark"):
        for scale in (1, 2):
            key = f"{theme}-{scale}"
            references[key] = read_reference(reference, theme, scale)
            jobs.append(dict(id=key, scale=scale, theme=theme, motion="reduce", scenario=scenario(out, key)))
    matrix = out / "matrix.json"
    matrix.write_text(json.dumps(jobs, indent=2))
    result = subprocess.run([cli, "test", "-p", "rufluent-swatches", "examples/swatches/src/Tab.rv",
                             "--engine", "native", "--ruvis-path", renderer, "--matrix", matrix, "--json"],
                            capture_output=True)
    (out / "matrix.trace.json").write_bytes(result.stdout)
    (out / "matrix.stderr.log").write_bytes(result.stderr)
    assert result.returncode == 0, out
    cases = json.loads(result.stdout)["cases"]
    for job, case in zip(jobs, cases, strict=True):
        data = case["result"]
        assert case["id"] == job["id"] and case["exitCode"] == 0 and data["ok"]
        assert data["behavior"] == "rust" and not data["requiresVm"]
        assert all(s["ok"] for s in data["steps"])
        compare(out, reference, report, job["id"], job["scale"], references[job["id"]], data["steps"])
    return int(bool(report["issues"]))


if __name__ == "__main__":
    sys.exit(main())
