"""Check text replacement, DOM state and accessible choices against a frozen ComboBox run."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from PIL import Image, ImageChops

if not __debug__:
    raise RuntimeError("Enable assertions")
cli, renderer, reference = map(Path, sys.argv[1:4])
assert not sys.argv[4:]
out = Path(tempfile.mkdtemp(prefix="combo-replacement-", dir="target/rust")).resolve()
print(out, flush=True)
profiles = [(theme, scale) for theme in ("light", "dark") for scale in (1, 2)]
result = {"cli": hashlib.sha256(cli.read_bytes()).hexdigest(), "cases": {}, "issues": []}
result["reference"] = reference.name
references, jobs = {}, []
actions = None


def command(action):
    if isinstance(action, str):
        return {"key": action}
    kind, = action
    if kind in ("focus", "select"):
        return action
    if kind == "insert":
        return {"type": action[kind]}
    assert kind in ("preedit", "commit")
    return {"ime": action}


for theme, scale in profiles:
    profile = f"{theme}-{scale}"
    web = json.loads((reference / f"{profile}.json").read_bytes())
    assert web["version"] == "9.75.0" and web["theme"] == theme and web["scale"] == scale
    assert len(web["cases"]) == 37 and web["cases"].keys() == web["states"].keys()
    if actions is None:
        actions = web["cases"]
        result["stableChildren"] = web.get("stableChildren", False)
    assert result["stableChildren"] == web.get("stableChildren", False)
    assert web["cases"] == actions
    for name, edits in actions.items():
        case = f"{profile}-{name}"
        rows = web["states"][name]
        references[case] = rows
        steps = []
        for index, (action, row) in enumerate(zip(edits, rows, strict=True)):
            steps.extend([command(action), {"advanceMs": 32}, {"tree": True}])
            if "image" in row:
                image = f"{case}-{index}.png"
                assert row["image"] == image
                sha = hashlib.sha256((reference / image).read_bytes()).hexdigest()
                assert row["hashes"] == [sha] * 5
                assert hashlib.sha256((reference / "frames" / (sha + ".png")).read_bytes()).hexdigest() == sha
                steps.append({"screenshot": (out / image).as_posix()})
        scenario = out / (case + ".json")
        scenario.write_text(json.dumps(steps, indent=2))
        jobs.append(dict(id=case, theme=theme, scale=scale, scenario=str(scenario), motion="reduce"))

assert len(jobs) == 148
assert sum(map(len, references.values())) == 1292
assert sum("image" in row for rows in references.values() for row in rows) == 32
matrix = out / "matrix.json"
matrix.write_text(json.dumps(jobs, indent=2))
run = subprocess.run([cli, "test", "-p", "rufluent-comboboxes", "examples/comboboxes/src/Replacement.rv",
                      "--engine", "native", "--ruvis-path", renderer, "--matrix", matrix, "--json"],
                     capture_output=True)
(out / "matrix.trace.json").write_bytes(run.stdout)
(out / "stderr.log").write_bytes(run.stderr)
data = json.loads(run.stdout)
assert not run.returncode and data["ok"], out
assert [c["id"] for c in data["cases"]] == list(references)


def edges(box):
    x, y = box["x"], box["y"]
    return x, y, x + box["width"], y + box["height"]


def line(nodes, prefix):
    label, = [n["text"] for n in nodes if (n.get("text") or "").startswith(prefix + " ")]
    assert label.endswith(".")
    return label


def compare(job, case):
    name, scale = job["id"], job["scale"]
    raw = case["result"]
    assert case["exitCode"] == 0 and raw["ok"] and not raw["requiresVm"] and raw["behavior"] == "rust"
    assert all(s["ok"] for s in raw["steps"])
    assert len(raw["steps"]) == len(json.loads(Path(job["scenario"]).read_bytes()))
    record = result["cases"][name] = {"steps": len(raw["steps"]), "maxEdge": 0, "boxes": 0, "states": []}
    trees = [s["elements"] for s in raw["steps"] if s["action"] == "tree"]
    for index, (nodes, row) in enumerate(zip(trees, references[name], strict=True)):
        def check(field, actual, expected):
            if actual != expected:
                result["issues"].append([name, index, field, actual, expected])

        combo, = [n for n in nodes if n.get("role") == "EditableComboBox"]
        focused, = [n for n in nodes if n.get("focused")]
        options = [n for n in nodes if n.get("role") == "Option"]
        popups = [n for n in nodes if n.get("role") == "ListBox"]
        active = combo["activeDescendant"]
        text = combo["selection"]
        # A native composition keeps the committed selection. Read its live range via the Web API.
        if text["composing"]:
            selection = list(map(int, line(nodes, "Preedit")[8:-1].split(",")))
        else:
            caret = text["caret"]
            start = caret - len(text["text"])
            assert start >= 0 and text["display"][start:caret] == text["text"]
            selection = [start, caret]
        values = dict(
            value=text["display"], focused=focused["label"], selection=selection,
            expanded=combo["expanded"],
            current=next((n["label"] for n in options if n["elementId"] == active), None),
            exposed=[[n["label"], n["selected"]] for n in options],
            labels=[line(nodes, key) for key in ("Mode", "Model", "History", "Events")],
        )
        for field, value in values.items():
            check(field, value, row[field])
        values["domOptions"] = line(nodes, "Options")[8:-1]
        check("domOptions", values["domOptions"],
              ",".join(f"{label}={str(selected).lower()}" for label, selected in row["options"]))
        check("active reference", active is not None, row["current"] is not None)
        check("listbox", len(popups), int(row["expanded"]))
        check("controls", combo["controls"], popups[0]["elementId"] if popups else None)
        parts = [nodes[nodes.index(combo)-1], combo, *popups, *options]
        check("boxes", len(parts), len(row["boxes"]))
        for j, (node, box) in enumerate(zip(parts, row["boxes"])):
            err = max(abs(a-b) for a,b in zip(edges(node["layoutBounds"]), edges(box)))
            record["boxes"] += 1
            record["maxEdge"] = max(err, record["maxEdge"])
            if err > 1:
                result["issues"].append([name, index, "geometry", j, err])
        if "image" in row:
            with Image.open(reference / row["image"]) as source, Image.open(out / row["image"]) as dest:
                assert source.size == dest.size == (620 * scale, 520 * scale)
                red, green, blue = ImageChops.difference(source.convert("RGB"), dest.convert("RGB")).split()
            diff = ImageChops.lighter(red, ImageChops.lighter(green, blue))
            values["pixels"] = []
            for j, box in enumerate(row["boxes"]):
                x, y, r, b = edges(box)
                for margin in (0, 4):
                    region = diff.crop(tuple(round(n*scale) for n in (x-margin,y-margin,r+margin,b+margin)))
                    over = sum(region.histogram()[9:])
                    values["pixels"].append([j, margin, over, region.getextrema()[1]])
                    if over > 0.01 * region.width * region.height:
                        result["issues"].append([name, index, "pixels", j, margin, over])
        record["states"].append(values)


for job, case in zip(jobs, data["cases"], strict=True):
    compare(job, case)
(out / "report.json").write_text(json.dumps(result, indent=2))
print(len(jobs), sum(c["steps"] for c in result["cases"].values()), len(result["issues"]))
sys.exit(int(bool(result["issues"])))
