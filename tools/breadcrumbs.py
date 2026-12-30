"""Replay the same navigation and activation sequence against the public Rust package."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from PIL import Image, ImageChops

if not __debug__:
    raise RuntimeError("Assertions required")
cli, renderer, reference, arrows = map(Path, sys.argv[1:5])
flags = set(sys.argv[5:])
assert flags <= {"--links", "--rtl", "--mixed"}
mixed = "--mixed" in flags
assert not (mixed and ("--links" in flags or "--rtl" in flags))
links, rtl = "--links" in flags, "--rtl" in flags
directory = Path("examples/breadcrumbs/src")
variant = ("Mixed" if mixed else "Links" if links else "") + ("Rtl" if rtl else "")
target = [directory / (variant + ".rv")] if variant else ["-p", "rufluent-breadcrumbs"]
root = Path(tempfile.mkdtemp(dir="target/rust", prefix="breadcrumbs-")).resolve()
print(root, flush=True)
report = {"cli": hashlib.sha256(cli.read_bytes()).hexdigest(), "cases": {}, "issues": []}


def edges(b):
    return b["x"], b["y"], b["x"] + b["width"], b["y"] + b["height"]


def compare(theme, scale):
    key = f"{theme}-{scale}"
    meta = json.loads((reference / (key + ".json")).read_bytes())
    states = meta["states"]
    assert meta["version"] == "9.75.0" and states["up7"]["events"] == ([0, 3, 6, 0] if links else [0, 4, 0])
    options = [*target, "--engine", "native", "--ruvis-path", renderer,
               "--theme", theme, "--scale", str(scale), "--motion", "reduce", "--json"]

    def run(cmd, *args):
        p = subprocess.run([cli, cmd, *options, *args], capture_output=True)
        (root / f"{key}.{cmd}.json").write_bytes(p.stdout)
        result = json.loads(p.stdout)
        assert not p.returncode and result["ok"], str(result["diagnostics"])[:420]
        assert not result["requiresVm"] and result["behavior"] == "rust"
        return result

    elements = run("tree")["elements"]
    assert [e["label"] for e in elements if e["role"] == "Navigation"] == ["Path", "Location", "History"]
    assert sum(e["role"] == "List" for e in elements) == 3
    items = [e for e in elements if e["role"] == "ListItem"]
    assert len(items) == 15
    controls = [e for e in elements if e["role"] in ("Button", "Link")]
    expected = [r for r in states["rest"]["rows"] if not r["hidden"]]
    for node, row in zip(controls, expected, strict=True):
        assert node["label"] == row["name"]
        assert node["type"] == row["tag"]
        assert node.get("href") == row["href"]
        assert row["role"] == node["role"].lower()
    actions = []
    indexes = {}

    def record(name):
        indexes[name] = len(actions)
        actions.extend({"inspect": label} for label in meta["names"])
        history = "".join(map(str, states[name]["events"]))
        actions.append({"assertVisible": f"Visited {history}."})
        actions.append({"screenshot": (root / f"{key}-{name}.png").as_posix()})

    record("rest")
    keys = ("Tab Enter Tab Tab Space Tab Tab Enter Shift+Tab Shift+Tab" if links else
            "Tab Enter Tab Tab Space Tab Tab Enter Tab Enter Tab Tab Shift+Tab")
    for i, press in enumerate(keys.split()):
        actions.append({"key": press})
        record(f"key{i}")
    buttons = [r for r in states["rest"]["rows"] if not r["hidden"]]
    for i in (0, 5, 7):
        x, y, right, bottom = edges(buttons[i]["box"])
        point = [round((x + right) / 2), round((y + bottom) / 2)]
        for action, state in [("pointerMove", "hover"), ("pointerDown", "down"), ("pointerUp", "up")]:
            actions.append({action: point})
            record(state + str(i))
    scenario = root / f"{key}.json"
    scenario.write_text(json.dumps(actions))
    steps = run("test", "--scenario", scenario)["steps"]
    assert len(steps) == len(actions) and all(step["ok"] for step in steps)
    assert list(indexes) == list(states)
    for state, entry in states.items():
        sample = key + "-" + state
        start = indexes[state]
        observed = iter(steps[start:start+9])
        source = reference / (sample + ".png")
        assert entry["frames"] == [hashlib.sha256(source.read_bytes()).hexdigest()] * 5
        web, native = [Image.open(p).convert("RGB") for p in (source, root / source.name)]
        assert web.size == native.size == (360 * scale, 180 * scale)
        r, g, b = ImageChops.difference(web, native).split()
        diff = ImageChops.lighter(ImageChops.lighter(r, g), b)
        rows = report["cases"][sample] = []
        for i, (row, node) in enumerate(zip(entry["rows"], items, strict=True)):
            assert node["accessibilityHidden"] == row["hidden"]
            bounds = edges(row["box"])
            error = max(abs(a-b) for a, b in zip(edges(node["layoutBounds"]), bounds))
            if not row["hidden"]:
                step = next(observed)
                sem = step["semantics"]
                assert sem["role"] == row["role"].capitalize() and sem["name"] == row["name"]
                error = max(error, *(abs(a-b) for a, b in zip(edges(step["layoutBounds"]), bounds)))
                for field in ("current", "disabled", "focus"):
                    value = sem["focused" if field == "focus" else field]
                    if value != row[field]:
                        report["issues"].append([sample, i, field, value, row[field]])
            if error > 1:
                report["issues"].append([sample, i, "layout", error])
            crop = diff.crop(tuple(round(n * scale) for n in bounds))
            over = sum(crop.histogram()[9:])
            rows.append({"maxEdge": error, "over": over, "peak": crop.getextrema()[1]})
            if over > crop.width * crop.height * .01:
                report["issues"].append([sample, i, "pixels", over])
    (root / "report.json").write_text(json.dumps(report, indent=2))
    print(key, len(actions), len(report["issues"]), flush=True)


def compare_arrows():
    expected = json.loads((arrows / "steps.json").read_bytes())
    scenario = directory.parent / ("arrows-rtl.json" if rtl else "arrows.json")
    actions = json.loads(scenario.read_bytes())
    assert len(expected) == 14 and actions == [
        action for step in expected for action in ({"key": step["key"]}, {"assertFocused": step["focus"]})
    ]
    result = subprocess.run([cli, "test", directory / ("ArrowsRtl.rv" if rtl else "Arrows.rv"), "--engine", "native",
                             "--ruvis-path", renderer, "--scenario", scenario, "--json"], capture_output=True)
    (root / "arrows.json").write_bytes(result.stdout)
    data = json.loads(result.stdout)
    assert not result.returncode and data["ok"], data["diagnostics"]
    assert not data["requiresVm"] and data["behavior"] == "rust"
    assert len(actions) == len(data["steps"]) and all(step["ok"] for step in data["steps"])
    report["arrowSteps"] = len(actions)


def check_activation():
    scenario = directory.parent / "activation.json"
    result = subprocess.run([cli, "test", directory / "Activation.rv", "--engine", "native",
                             "--ruvis-path", renderer, "--scenario", scenario, "--json"], capture_output=True)
    (root / "activation.json").write_bytes(result.stdout)
    data = json.loads(result.stdout)
    assert not result.returncode and data["ok"], data["diagnostics"]
    assert not data["requiresVm"] and data["behavior"] == "rust"
    assert len(json.loads(scenario.read_bytes())) == len(data["steps"]) == 22
    assert all(s["ok"] for s in data["steps"])
    report["activationSteps"] = len(data["steps"])


compare_arrows()
if links:
    check_activation()
for theme in ("light", "dark"):
    for scale in (1, 2):
        compare(theme, scale)
print(report["issues"][:4])
sys.exit(int(bool(report["issues"])))
