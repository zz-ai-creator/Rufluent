"""Check text replacement, DOM state and accessible choices against a frozen ComboBox run."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

from PIL import Image, ImageChops
from gallery_pixels import check_viewport
from visual_matrix import VisualMatrix

if not __debug__:
    raise RuntimeError("Enable assertions")
parser = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
parser.add_argument("--case", action="append", help="Validate one named sequence across all four profiles")
args, rest = parser.parse_known_args()
matrix = VisualMatrix("comboboxes", rest, prefix="combo-replacement")
reference = matrix.args.reference
profiles = [(theme, scale) for theme in ("light", "dark") for scale in (1, 2)]
result = matrix.report
result["reference"] = reference.name
references = {}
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
    assert sum(map(len, web["states"].values())) == 323
    assert sum("image" in row for rows in web["states"].values() for row in rows) == 8
    if actions is None:
        actions = web["cases"]
        if args.case and not set(args.case) <= actions.keys():
            parser.error("Unknown replacement sequence")
        result["sequences"] = [name for name in actions if not args.case or name in args.case]
        result["stableChildren"] = web.get("stableChildren", False)
    assert result["stableChildren"] == web.get("stableChildren", False)
    assert web["cases"] == actions
    for name, edits in actions.items():
        case = f"{profile}-{name}"
        rows = web["states"][name]
        steps = []
        for index, (action, row) in enumerate(zip(edits, rows, strict=True)):
            steps.extend([command(action), {"advanceMs": 32}, {"tree": True}])
            if "image" in row:
                image = f"{case}-{index}.png"
                assert row["image"] == image
                sha = hashlib.sha256((reference / image).read_bytes()).hexdigest()
                assert row["hashes"] == [sha] * 5
                assert hashlib.sha256((reference / "frames" / (sha + ".png")).read_bytes()).hexdigest() == sha
                steps.append({"screenshot": (matrix.root / image).as_posix()})
        if name in result["sequences"]:
            references[case] = rows
            matrix.add(case, theme, scale, steps, "reduce")

assert len(matrix.jobs) == 4 * len(result["sequences"])
results = matrix.run(source="examples/comboboxes/src/Replacement.rv")
assert list(results) == list(references)


def edges(box):
    x, y = box["x"], box["y"]
    return x, y, x + box["width"], y + box["height"]


def line(nodes, prefix):
    label, = [n["text"] for n in nodes if (n.get("text") or "").startswith(prefix + " ")]
    assert label.endswith(".")
    return label


def compare(job, raw):
    name, scale = job["id"], job["scale"]
    assert raw["ok"] and not raw["requiresVm"] and raw["behavior"] == "rust"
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
        # The Scene flag describes an explicit menu declaration. It does
        # not encode the implicit listbox of an editable combobox.
        check("explicit menu", combo["hasPopup"], False)
        if row["current"] is not None:
            check("DOM active reference", combo["ariaActiveDescendant"], active)
            targets = [n["id"] for n in options if n["elementId"] == active]
            check("DOM active instance", targets, [combo["ariaActiveDescendantId"]])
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
            web = reference / row["image"]
            profile = f"{job['theme']}-{scale}"
            regions = matrix.regions(web, scale, reference / f"{profile}.json",
                                     f"/states/{name[len(profile)+1:]}/{index}")
            with Image.open(web) as source, Image.open(matrix.root / row["image"]) as dest:
                assert source.size == dest.size == (620 * scale, 520 * scale)
                red, green, blue = ImageChops.difference(source.convert("RGB"), dest.convert("RGB")).split()
            diff = ImageChops.lighter(red, ImageChops.lighter(green, blue))
            values["viewport"] = check_viewport(diff, result["issues"], name, index)
            values["pixels"] = []
            for j, box in enumerate(row["boxes"]):
                x, y, r, b = edges(box)
                regions.append(dict(name=f"part-{j}", box=[x, y, r-x, b-y], probes=[]))
                for margin in (0, 4):
                    region = diff.crop((max(0, round((x-margin)*scale)), max(0, round((y-margin)*scale)),
                                        min(diff.width, round((r+margin)*scale)),
                                        min(diff.height, round((b+margin)*scale))))
                    assert region.width and region.height
                    over = sum(region.histogram()[9:])
                    values["pixels"].append([j, margin, over, region.getextrema()[1]])
                    if over > 0.01 * region.width * region.height:
                        result["issues"].append([name, index, "pixels", j, margin, over])
        record["states"].append(values)


for job in matrix.jobs:
    compare(job, results[job["id"]])
matrix.finish()
print(len(matrix.jobs), sum(c["steps"] for c in result["cases"].values()), len(result["issues"]))
sys.exit(int(bool(result["issues"])))
