"""Compare provider and local direction using four profiles in one native matrix."""
import json
from PIL import Image, ImageChops
from visual_matrix import VisualMatrix, digest, region_from_crop, static_template_order


def collect(matrix, theme, scale):
    key = f"{theme}-{scale}"
    source = matrix.args.reference / f"{key}.json"
    ref = json.loads(source.read_bytes())
    states = ref["states"]
    assert ref["version"] == "9.75.0"
    assert [s["direction"] for s in states] == ["ltr", "rtl", "ltr"] and states[0]["groups"] == states[2]["groups"]
    actions = []
    for i in range(3):
        if i:
            actions.extend([{"click": "Reverse"}, {"advanceMs": 300}])
        actions.extend([{"tree": True}, {"screenshot": (matrix.root / f"{key}-{i}.png").as_posix()}])
    matrix.add(key, theme, scale, actions)
    return key, source, states, scale, actions


def edges(box):
    x, y, w, h = (box[k] for k in ("x", "y", "width", "height"))
    return x, y, x+w, y+h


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
        zones = matrix.regions(path, scale, source, f"/states/{i}")
        assert len(state["groups"]) == 6
        frame = []
        nodes = static_template_order(steps[4*i]["elements"])
        indices = [n for n, el in enumerate(nodes)
                   if el["role"] in ("Button", "Link", "Heading") or el["text"] == "Workspace"]
        assert len(indices) == 61 and nodes[indices[0]]["label"] == "Reverse"
        ids = [nodes[n]["id"] for n in indices]
        assert len(set(ids)) == 61
        if i == 0:
            initial_ids = ids
        assert ids == initial_ids
        for j, rows in enumerate(state["groups"]):
            assert len(rows) == 10
            for k, row in enumerate(rows):
                assert row["dir"] == [state["direction"], "ltr", "rtl"][j//2]
                pos = indices[1 + j*10 + k] - int(k == 0)
                item = nodes[pos]
                label = nodes[pos + (3 if k in (2, 5) else 1)]
                assert item["type"] == row["tag"] and label["text"] == row["text"]
                assert item["role"] == {"button":"Button", "a":"Link", "div":None, "h3":"Heading"}[row["tag"]]
                if k in (2, 9):
                    assert item["href"] == "#" + row["text"].lower()
                if k == 6:
                    assert item["expanded"]
                selected = k == (7 if j%2 else 4)
                if k >= 4:
                    assert item["current"] == ("page" if selected else "false")

                x, y, right, bottom = edges(row["box"])
                bounds = []
                def check(part, native, expected):
                    actual = edges(native["layoutBounds"])
                    bounds.append([part, max(abs(a-b) for a, b in zip(actual, expected, strict=True))])

                check("row", item, edges(row["box"]))
                # A heading fills the entire row, including its anonymous text box.
                if k != 3:
                    check("label", label, edges(row["textBox"]))
                assert len(row["parts"]) == (2 if k in (2, 5, 6) else 0)
                for n, part in enumerate(row["parts"]):
                    check(f"icon{n}", nodes[pos+1+n+int(k == 6)], edges(part["box"]))

                def pixels(rect):
                    crop = diff.crop(tuple(round(v*scale) for v in rect))
                    return sum(crop.histogram()[9:]), crop.width*crop.height, crop.getextrema()[1]

                probes = [[(x+right)/2, y+3]]
                if selected:
                    # Chrome reports the computed inset before the negative inline margin.
                    left, end, width, height = [float(v.removesuffix("px")) for v in row["after"]]
                    assert (width, height) == (4, 20)
                    start = x+left if row["dir"] == "rtl" else right-end-width
                    top = (bottom+y-height)/2
                    # The clipped subitem marker is absent from the visible native tree.
                    # Check its pixels in both cases. Only Home has a visible marker box.
                    if k == 4:
                        assert nodes[pos+2]["type"] == "span"
                        check("marker", nodes[pos+2], (start, top, start+width, top+height))
                    marker, size, _ = pixels((start-1, top-1, start+5, top+21))
                    if 100*marker > size:
                        issues.append([key, i, j, k, "marker", marker])
                    # The group clips a subitem's outside marker.
                    if k == 4:
                        probes.append([start+2, top+10])
                if any(delta > 1 for _, delta in bounds):
                    issues.append([key, i, j, k, "bounds", bounds])
                box = [x-8, y-4, right+8, bottom+4]
                count, area, peak = pixels(box)
                flat = max(diff.getpixel((round(px*scale), round(py*scale))) for px, py in probes)
                name = f"{j+1}.{k+1} {row['text']}"
                zones.append(region_from_crop(name, box, probes, round_at_scale=scale))
                frame.append(dict(name=name, over8=count, area=area, peak=peak, flat=flat, edges=bounds))
                if count*100 > area:
                    issues.append([key, i, j, k, "pixels", count, area])
                if flat > 1:
                    issues.append([key, i, j, k, "flat", flat])
        case["frames"].append(frame)
    if digest(matrix.root / f"{key}-0.png") != digest(matrix.root / f"{key}-2.png"):
        issues.append([key,"restore"])


def run():
    matrix = VisualMatrix("nav", prefix="nav-direction")
    jobs = [collect(matrix, theme, scale) for theme in ("light", "dark") for scale in (1, 2)]
    results = matrix.run(source="examples/nav/src/Direction.rv")
    for job in jobs:
        compare(matrix, results[job[0]], *job)
    matrix.finish()
    print("Profiles", len(jobs), "issues", len(matrix.report["issues"]))
    return int(bool(matrix.report["issues"]))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    raise SystemExit(run())
