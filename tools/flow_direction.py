"""Compare provider and local direction using four profiles in one native matrix."""
from context_regions import context_bounds
import json
from PIL import Image, ImageChops
from visual_matrix import VisualMatrix, digest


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


def edges(box):
    return box["x"], box["y"], box["x"] + box["width"], box["y"] + box["height"]


def compare_bounds(row, nodes, k):
    parts = row["parts"]
    regions = [("root", row["box"], nodes[0])]
    def part(name, node, nth=0):
        entry = [p for p in parts if p["name"] == name][nth]
        regions.append((name, entry["box"], node))

    if k < 2:
        buttons = [n for n in nodes if n["role"] == "Button"]
        assert [n["label"] for n in buttons] == (["Review","Save"] if k == 0 else ["Open"])
        for index, button in enumerate(buttons):
            part("fui-Button", button, index)
        part("fui-CardFooter__action", nodes[-3])
    elif k == 2:
        assert nodes[3]["label"] == "Sharing" and nodes[4]["label"] == "Dismiss"
        part("fui-TeachingPopoverHeader__icon", nodes[1])
        part("span", nodes[2])
        part("fui-TeachingPopoverHeader__dismissButton", nodes[4])
        part("fui-Icon", nodes[5])
    elif k < 6:
        assert nodes[2]["role"] == "Label" and nodes[6]["role"] == "TextInput"
        assert nodes[2]["label"] == nodes[6]["label"] == parts[0]["text"]
        assert nodes[-1]["label"] == parts[3]["text"]
        part("fui-Label", nodes[2])
        part("fui-Input", nodes[5])
        part("fui-Input__input", nodes[6])
        part("fui-Field__validationMessage", nodes[8])
        part("fui-Field__validationMessageIcon", nodes[9])
    else:
        assert nodes[0]["role"] == "Image"
        items = [n for n in nodes if n["type"] == "span" and not n["label"]]
        assert len(items) == (1 if k == 10 else 5)
        for index, item in enumerate(items):
            part("fui-RatingItem", item, index)
        labels = [n for n in nodes if n["type"] == "span" and n["label"]]
        assert [n["text"] for n in labels] == [
            ("· " if p["name"] == "fui-RatingDisplay__countText" else "") + p["text"]
            for p in parts if p["name"] in ("fui-RatingDisplay__valueText", "fui-RatingDisplay__countText")]
        part("fui-RatingDisplay__valueText", labels[0])
        if len(labels) == 2:
            part("fui-RatingDisplay__countText", labels[1])
    return [[name, max(abs(a-b) for a,b in zip(edges(node["layoutBounds"]), edges(box)))]
            for name,box,node in regions]


def columns(elements):
    # Split at each Review button, then use the labelled children to find their containers.
    starts = [i-2 for i,n in enumerate(elements) if n["role"] == "Button" and n["label"] == "Review"]
    assert len(starts) == 3
    starts.append(len(elements))
    for start, end in zip(starts, starts[1:]):
        nodes = elements[start:end]
        offsets = [1]
        for i,n in enumerate(nodes):
            if n["role"] in ("Label","Image"):
                offsets.append(i - (2 if n["role"] == "Label" else 0))
            if n["role"] == "Button" and n["label"] in ("Open","Dismiss"):
                offsets.append(i - (2 if n["label"] == "Open" else 4))
        assert len(offsets) == 11 and offsets == sorted(set(offsets))
        offsets.append(len(nodes))
        yield [nodes[start:end] for start,end in zip(offsets,offsets[1:])]




def compare(matrix, result, key, source, states, scale, actions):
    steps = result["steps"]
    assert result["behavior"] == "rust" and not result["requiresVm"]
    assert all(s["ok"] and s["action"] in a for s, a in zip(steps, actions, strict=True))
    case = matrix.report["cases"][key] = dict(steps=len(steps), frames=[])
    issues = matrix.report["issues"]
    for i, state in enumerate(states):
        path = source.parent / f"{key}-{i}.png"
        assert state["hashes"] == [digest(path)] * 5
        web, native = [Image.open(p).convert("RGB") for p in (path, matrix.root / path.name)]
        assert web.size == native.size == (988 * scale, 660 * scale)
        r, g, b = ImageChops.difference(web, native).split()
        diff = ImageChops.lighter(ImageChops.lighter(r, g), b)
        viewport = sum(diff.histogram()[9:])
        if viewport*100 > diff.width*diff.height:
            issues.append([key, i, "viewport", viewport])
        case.setdefault("viewport", []).append(viewport)
        frame = []
        zones = matrix.regions(path, scale, source, f"/states/{i}")
        assert len(state["groups"]) == 3
        groups = columns(steps[i*3]["elements"])
        for j, (rows, native_rows) in enumerate(zip(state["groups"], groups, strict=True)):
            assert len(rows) == 11
            for k, row in enumerate(rows):
                assert row["direction"] == [state["direction"], "ltr", "rtl"][j]
                x, y, w, h = [row["box"][f] for f in ("x","y","width","height")]
                crop = diff.crop(context_bounds(diff.size, scale, (x, y, x+w, y+h), 4))
                count, area = sum(crop.histogram()[9:]), crop.width * crop.height
                probes = [[x+1, y-2], [x+w-1, y+h+2]]
                # A min-content grid track can extend outside its field. Check the
                # complete editor as well as the original field rectangle.
                for part in row["parts"]:
                    bx, by, bw, bh = (part["box"][axis] for axis in ("x", "y", "width", "height"))
                    if part["name"] == "fui-Input":
                        region = diff.crop(context_bounds(diff.size, scale, (bx, by, bx+bw, by+bh), 4))
                        overflow = sum(region.histogram()[9:])
                        if overflow*100 > region.width*region.height:
                            issues.append([key, i, j, k, "input", overflow])
                        zones.append(dict(name=f"{j+1}.{k+1} editor", box=[bx, by, bw, bh]))
                        probes.extend([[bx+bw/2, by+bh/2], [bx+bw/2, by+bh-1/scale]])
                    elif part["name"] == "fui-Button":
                        probes.extend([[bx+6, by+bh/2], [bx+bw/2, by]])
                    elif part["name"] == "fui-TeachingPopoverHeader__icon":
                        probes.append([bx+bw/2, by+bh/2])
                if k >= 6:
                    star = row["parts"][0]["box"]
                    probes.append([star["x"]+star["width"]/2, star["y"]+star["height"]/2])
                flat = max(diff.getpixel((round(a*scale), round(b*scale))) for a,b in probes)
                zones.append(dict(name=f"{j+1}.{k+1} {row['name']}",box=[x,y,w,h],probes=probes))
                deltas = compare_bounds(row, native_rows[k], k)
                frame.append(dict(edges=deltas, name=row["name"],over8=count,area=area,peak=crop.getextrema()[1],flat=flat))
                if count*100 > area or flat > 1 or any(d > 1 for _, d in deltas):
                    issues.append([key,i,j,k,count,area,flat,[item for item in deltas if item[1] > 1]])
        case["frames"].append(frame)
    if digest(matrix.root / f"{key}-0.png") != digest(matrix.root / f"{key}-2.png"):
        issues.append([key, "restore"])


def run():
    matrix = VisualMatrix("cards", prefix="flow-direction")
    jobs = [collect(matrix, theme, scale) for theme in ("light", "dark") for scale in (1, 2)]
    results = matrix.run(source="examples/cards/src/Direction.rv")
    for job in jobs:
        compare(matrix, results[job[0]], *job)
    matrix.finish()
    print("Profiles", len(jobs), "issues", len(matrix.report["issues"]))
    return int(bool(matrix.report["issues"]))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    raise SystemExit(run())
