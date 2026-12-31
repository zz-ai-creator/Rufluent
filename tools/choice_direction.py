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
            actions.extend([{"click": "Reverse"}, {"advanceMs": 300}])
        actions.extend([{"tree": True}, {"screenshot": (matrix.root / f"{key}-{i}.png").as_posix()}])
    matrix.add(key, theme, scale, actions)
    return key, source, states, scale, actions



def edges(box):
    x, y, w, h = (box[k] for k in ("x", "y", "width", "height"))
    return x, y, x+w, y+h


def geometry(row, nodes, index):
    field = nodes[index]
    role = field["role"]
    assert row["name"] == "fui-" + role
    targets = {row["name"]: index-1}
    parts = {p["name"]: p for p in row["parts"] if p["box"]["width"]}
    if role == "Select":
        targets.update({"fui-Select__select": index, "fui-Select__icon": index+2, "fui-Icon": index+3})
        assert field["label"] == parts["fui-Select__select"]["label"]
        assert field["value"] == "PDF file" and parts["fui-Select__select"]["value"] == "pdf"
    else:
        label = next(i for i in range(index+2, index+4) if nodes[i]["role"] == "Label")
        targets.update({row["name"]+"__input": index, row["name"]+"__indicator": index+1, "fui-Label": label})
        if "fui-Icon" in parts:
            targets["fui-Icon"] = index+2
        if "fui-Label__required" in parts:
            targets["fui-Label__required"] = label+2
        control = parts[row["name"]+"__input"]
        assert field["label"] == parts["fui-Label"]["text"].removesuffix("*")
        assert field["checked"] == ("mixed" if control["mixed"] else control["checked"])
        assert field["required"] == ("fui-Label__required" in parts)
    parts[row["name"]] = row
    assert parts.keys() == targets.keys()
    results = []
    for name, idx in targets.items():
        # A checked switch translates its SVG after layout.
        box = nodes[idx]["bounds" if role == "Switch" and name == "fui-Icon" else "layoutBounds"]
        delta = max(abs(a-b) for a, b in zip(edges(parts[name]["box"]), edges(box)))
        results.append([name, delta])
    return results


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
        assert len(state["groups"]) == 3
        nodes = steps[i*4]["elements"]
        controls = [n for n, item in enumerate(nodes) if item["role"] in ("Checkbox", "Radio", "Switch", "Select")]
        assert len(controls) == 45
        for j, rows in enumerate(state["groups"]):
            assert len(rows) == 15
            for k,row in enumerate(rows):
                assert row["direction"] == [state["direction"], "ltr", "rtl"][j]
                bounds = geometry(row, nodes, controls[j*15+k])
                if any(delta > 1 for _, delta in bounds):
                    issues.append([key, i, j, k, "bounds", bounds])
                x, y, w, h = [row["box"][f] for f in ("x","y","width","height")]
                crop = diff.crop(context_bounds(diff.size, scale, (x, y, x+w, y+h), 4))
                count, area = sum(crop.histogram()[9:]), crop.width * crop.height
                probes = [[x+1,y-2],[x+w-1,y+h+2]]
                if k >= 12:
                    probes.extend([[x+w/2,y], [x+w/2,y+h-1/scale], [x+w/2,y+h/2]])
                flat = max(diff.getpixel((round(a*scale), round(b*scale))) for a,b in probes)
                zones.append(dict(name=f"{j+1}.{k+1} {row['name']}",box=[x,y,w,h],probes=probes))
                frame.append(dict(name=row["name"],over8=count,area=area,peak=crop.getextrema()[1],flat=flat,edges=bounds))
                if count*100 > area or flat > 1:
                    issues.append([key,i,j,k,count,area,flat])
        case["frames"].append(frame)
    if digest(matrix.root / f"{key}-0.png") != digest(matrix.root / f"{key}-2.png"):
        issues.append([key,"restore"])


def run():
    matrix = VisualMatrix("checkboxes", prefix="choice-direction")
    jobs = [collect(matrix, theme, scale) for theme in ("light", "dark") for scale in (1, 2)]
    results = matrix.run(source="examples/checkboxes/src/Direction.rv")
    for job in jobs:
        compare(matrix, results[job[0]], *job)
    matrix.finish()
    print("Profiles", len(jobs), "issues", len(matrix.report["issues"]))
    return int(bool(matrix.report["issues"]))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    raise SystemExit(run())
