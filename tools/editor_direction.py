"""Compare provider and local direction using four profiles in one native matrix."""
from context_regions import context_bounds
import json
from PIL import Image, ImageChops
from visual_matrix import VisualMatrix, digest, static_template_order


def collect(matrix, theme, scale):
    key = f"{theme}-{scale}"
    source = matrix.args.reference / f"{key}.json"
    ref = json.loads(source.read_bytes())
    states = ref["states"]
    assert ref["version"] == "9.75.0"
    assert [s["direction"] for s in states] == ["ltr", "rtl", "ltr"] and states[0] == states[2]
    actions = []
    for i in range(3):
        if i:
            actions.append({"click": "Reverse"})
        actions.extend([{"tree": True}, {"screenshot": (matrix.root / f"{key}-{i}.png").as_posix()}])
    matrix.add(key, theme, scale, actions)
    return key, source, states, scale, actions



# Native node counts and offsets into one control, in template order.
# Compare both the expandable target and the icon drawn inside it.
LAYOUT = {
    "Label": (3, (2,), "Label"),
    "Input": (3, (1, 2), "SearchBox"),
    "Combobox": (5, (2, 3, 4), "EditableComboBox"),
    "SpinButton": (8, (1, 3, 4, 5, 6), "SpinButton"),
    "TagPickerControl": (5, (2, 3, 4), "EditableComboBox"),
    "Dropdown": (6, (2, 4, 5), "ComboBox"),
}


def editor_columns(elements, groups):
    """Check the static EditorColumn structure before interpreting any field slots."""
    nodes = static_template_order(elements)
    labels = [i for i, node in enumerate(nodes) if node["role"] == "Label"]
    if len(groups) != 3 or len(labels) != 9:
        raise ValueError(f"Expected three columns of three labels, got {len(groups)} columns and {len(labels)} labels")
    starts = labels[::3]
    columns = []
    for index, (start, rows) in enumerate(zip(starts, groups, strict=True)):
        # Each subsequent column is inside a local dir wrapper and an editors div.
        stop = starts[index + 1] - 2 if index + 1 < len(starts) else len(nodes)
        expected = sum(LAYOUT[row["name"].removeprefix("fui-")][0] for row in rows)
        if stop - start != expected:
            raise ValueError(f"EditorColumn {index+1} template mismatch: expected {expected} "
                             f"control nodes, got {stop-start}. Check capture and scorer revisions.")
        columns.append(nodes[start:stop])
    return columns


def edges(rect):
    x, y, w, h = (rect[f] for f in ("x", "y", "width", "height"))
    return x, y, x+w, y+h


def geometry(row, nodes):
    kind = row["name"].removeprefix("fui-")
    size, offsets, role = LAYOUT[kind]
    parts = [p for p in row["parts"] if p["box"]["width"] and p["box"]["height"]]
    if kind == "Input":
        # contentBefore contains the SVG. Dismiss is hidden while empty.
        parts = [p for p in parts if p["name"].startswith("fui-Input__")]
    if kind == "TagPickerControl":
        parts = [p for p in parts if p["name"] != "fui-TagPickerControl__aside"]
    if kind == "Label":
        assert nodes[0]["role"] == role and nodes[0]["label"] == "Name"
        assert nodes[2]["label"] == parts[0]["text"] == "*"
    else:
        field = nodes[2 if kind == "Input" else offsets[0]]
        assert field["role"] == role and field["expanded"] in (None, False)
        part = parts[-1] if kind == "Input" else parts[0]
        assert field["value"] == part["text" if kind == "Dropdown" else "value"]
    results = []
    for idx, part in zip((0, *offsets), (row, *parts), strict=True):
        item = nodes[idx]
        if part.get("label"):
            assert item["label"] == part["label"]
        delta = max(abs(a-b) for a, b in zip(edges(part["box"]), edges(item["layoutBounds"])))
        results.append([part["name"], delta])
    return size, results


def editor_region(name, box, scale, field):
    x, y, w, h = box
    # Keep the two surrounding background probes separate from the control.
    margin = [[x+1, y-2], [x+w-1, y+h+2]]
    inside = [[x+w/2, y], [x+w/2, y+h-1/scale], [x+w/2, y+h/2]] if field else []

    def samples(points):
        return [[round(v * scale) / scale for v in point] for point in points]

    return dict(name=name, box=box, probes=samples(inside), marginProbes=samples(margin))


def compare(matrix, result, key, source, states, scale, actions):
    steps = result["steps"]
    assert result["behavior"] == "rust" and not result["requiresVm"]
    assert all(s["ok"] and s["action"] in a for s, a in zip(steps, actions, strict=True))
    case = matrix.report["cases"][key] = dict(steps=len(steps), frames=[])
    issues = matrix.report["issues"]
    for i, state in enumerate(states):
        path = source.parent / f"{key}-{i}.png"
        assert state["hashes"] == [digest(path)] * 5
        with Image.open(path) as web, Image.open(matrix.root / path.name) as native:
            assert web.size == native.size == (988*scale, 854*scale)
            r, g, b = ImageChops.difference(web.convert("RGB"), native.convert("RGB")).split()
        diff = ImageChops.lighter(ImageChops.lighter(r, g), b)
        viewport = sum(diff.histogram()[9:])
        if viewport*100 > diff.width*diff.height:
            issues.append([key,i,"viewport",viewport])
        case.setdefault("viewport", []).append(viewport)
        frame = []
        zones = matrix.regions(path, scale, source, f"/states/{i}")
        columns = editor_columns(steps[3*i]["elements"], state["groups"])
        for j, (rows, nodes) in enumerate(zip(state["groups"], columns, strict=True)):
            assert len(rows) == 17
            pos = 0
            for k,row in enumerate(rows):
                assert row["direction"] == [state["direction"], "ltr", "rtl"][j]
                size, bounds = geometry(row, nodes[pos:])
                pos += size
                if any(d > 1 for _, d in bounds):
                    issues.append([key, i, j, k, "bounds", bounds])
                x, y, w, h = [row["box"][f] for f in ("x","y","width","height")]
                crop = diff.crop(context_bounds(diff.size, scale, (x, y, x+w, y+h), 4))
                count, area = sum(crop.histogram()[9:]), crop.width * crop.height
                zone = editor_region(f"{j+1}.{k+1} {row['name']}", [x, y, w, h], scale, k >= 3)
                probes = zone["marginProbes"] + zone["probes"]
                flat = max(diff.getpixel((round(a*scale), round(b*scale))) for a,b in probes)
                zones.append(zone)
                frame.append(dict(name=row["name"],over8=count,area=area,peak=crop.getextrema()[1],flat=flat,edges=bounds))
                if count*100 > area or flat > 1:
                    issues.append([key,i,j,k,count,area,flat])
            assert pos == len(nodes)  # Consume every control in this column exactly once.
        case["frames"].append(frame)
    if digest(matrix.root / f"{key}-0.png") != digest(matrix.root / f"{key}-2.png"):
        issues.append([key,"restore"])


def run():
    matrix = VisualMatrix("fields", prefix="editor-direction")
    jobs = [collect(matrix, theme, scale) for theme in ("light", "dark") for scale in (1, 2)]
    results = matrix.run(source="examples/fields/src/Direction.rv")
    for job in jobs:
        compare(matrix, results[job[0]], *job)
    matrix.finish()
    print("Profiles", len(jobs), "issues", len(matrix.report["issues"]))
    return int(bool(matrix.report["issues"]))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    raise SystemExit(run())
