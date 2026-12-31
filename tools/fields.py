"""Compare field labels, editor context and validation against React."""
from context_regions import context_bounds
import json
from pathlib import Path
import sys

from PIL import Image, ImageChops
from visual_matrix import VisualMatrix, digest

if not __debug__:
    raise RuntimeError("Assertions required")
matrix = VisualMatrix("fields")
reference = matrix.args.reference
report = matrix.report
report["references"] = {}
cases = {}


def edges(box):
    x, y = box["x"], box["y"]
    return x, y, x + box["width"], y + box["height"]


def prepare(theme, scale, orientation):
    key = f"{theme}-{scale}-{orientation}"
    record = reference / f"{key}.json"
    report["references"][key] = digest(record)
    meta = json.loads(record.read_bytes())
    assert meta["version"] == "9.75.0"
    source = reference / (key + ".png")
    assert meta["frames"] == [digest(source)] * 5
    rows = meta["rows"]
    assert len(rows) == 5 and len(meta["live"]) == 7 and all(r["linked"] for r in rows)
    actions = [{"click": "Rotate"}] if orientation == "horizontal" else []
    for row in rows:
        for role in ("Label", "TextInput"):
            actions.append({"inspect": {"label": row["label"], "role": role}})
    image = matrix.root / source.name
    actions.append({"screenshot": image.as_posix()})
    labels = {row["label"]: row["labelBox"] for row in rows}
    live = iter(meta["live"])
    messages = {"Alias": "Enter an alias", "Code": "Check code", "Address": "Verified"}
    for action in json.loads(Path("examples/fields/test.json").read_bytes()):
        if "click" in action:
            x, y, right, bottom = edges(labels[action["click"]])
            point = [round((x + right) / 2), round((y + bottom) / 2)]
            actions.extend({event: point} for event in ("pointerMove", "pointerDown", "pointerUp"))
        else:
            actions.append(action)
            if "inspect" in action:
                row = next(live)
                assert action["inspect"]["label"] == row["label"]
                if row["label"] in messages:
                    assertion = "assertVisible" if row["alert"] else "assertHidden"
                    actions.append({assertion: {"role": "Alert", "label": messages[row["label"]]}})
    assert next(live, None) is None
    matrix.add(key, theme, scale, actions)
    cases[key] = (scale, actions, meta, source, image, record)


def compare(key, data):
    scale, actions, meta, source, image, record = cases[key]
    rows = meta["rows"]
    assert data["ok"], str(data["diagnostics"])[:500]
    assert not data["requiresVm"] and data["behavior"] == "rust"
    assert len(actions) == len(data["steps"]) and all(s["ok"] for s in data["steps"])
    entries = [s for s in data["steps"] if s["action"] == "inspect"]
    assert len(entries) == 17
    case = report["cases"][key] = {"steps": len(actions), "maxEdge": 0, "regions": {}}
    for index, (step, row) in enumerate(zip(entries, [r for r in rows for _ in range(2)] + meta["live"])):
        label = row["label"]
        is_label = index < 10 and index % 2 == 0
        sem = step["semantics"]
        assert sem["name"] == label and sem["role"] == ("Label" if is_label else "TextInput")
        box = row["labelBox" if is_label else "editor"]
        edge = max(abs(a-b) for a,b in zip(edges(step["layoutBounds"]), edges(box)))
        case["maxEdge"] = max(case["maxEdge"], edge)
        if edge > 1:
            report["issues"].append([key, index, label, "layout", step["layoutBounds"], box])
        if not is_label:
            expected = {p: row[p] for p in ("required", "value", "focused", "description")}
            expected["invalid"] = row["invalid"] == "true"
            expected["multiline"] = label == "Comments"
            for prop, value in expected.items():
                actual = (sem[prop] or "") if prop == "description" else sem[prop]
                if actual != value:
                    report["issues"].append([key, index, label, prop, actual, value])
    a, b = (Image.open(p).convert("RGB") for p in (image, source))
    assert a.size == b.size == (512 * scale, 512 * scale)
    red, green, blue = ImageChops.difference(a, b).split()
    diff = ImageChops.lighter(ImageChops.lighter(red, green), blue)
    zones = matrix.regions(source, scale, record, "/frames")
    if "rotation" in meta:
        box = meta["rotation"]
        zones.append({"name": "Rotate", "box": [box[k] for k in ("x", "y", "width", "height")]})
    for row in rows:
        for part in ("field", "labelBox", "frame", "editor", "message", "hint"):
            box = row[part]
            if box is not None:
                zones.append({"name": f"{row['label']} {part}",
                              "box": [box[k] for k in ("x", "y", "width", "height")]})
        x, y, r, bottom = edges(row["field"])
        region = diff.crop(context_bounds(diff.size, scale, (x, y, r, bottom), 4))
        count = sum(region.histogram()[9:])
        case["regions"][row["label"]] = [sum(region.histogram()[1:]), count, region.getextrema()[1]]
        if count > region.width * region.height * .01:
            report["issues"].append([key, row["label"], "pixels", count])
    print(key, case["maxEdge"], len(report["issues"]), flush=True)


for theme in ("light", "dark"):
    for scale in (1, 2):
        for layout in ("vertical", "horizontal"):
            prepare(theme, scale, layout)

if matrix.args.recheck:
    original = json.loads((matrix.root / "report.json").read_bytes())
    if original["references"] != report["references"]:
        raise ValueError("Browser evidence changed")
for key, result in matrix.run().items():
    compare(key, result)
matrix.finish()
sys.exit(int(bool(report["issues"])))
