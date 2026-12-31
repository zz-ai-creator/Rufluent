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


def geometry(row, nodes, cursor):
    parts = row["parts"]
    interaction = row["name"] == "fui-InteractionTag"
    assert interaction or row["name"] == "fui-Tag"
    primary = cursor + 1
    label = primary + 1
    assert nodes[cursor]["type"] == "div"
    assert nodes[primary]["type"] == ("button" if interaction else row["tag"])
    title = parts[int(interaction)]
    assert title["name"].endswith("__primaryText")
    assert nodes[label+1]["label"] == title["text"]
    pair = any(el["name"].endswith("__secondaryText") for el in parts)
    targets = [(row, cursor if interaction else primary)]
    if interaction:
        targets.append((parts[0], primary))
    if pair:
        # The two browser spans carry their own side padding.
        # Rufluent puts that padding on the common label container.
        for j, part in enumerate(parts[int(interaction):int(interaction)+2]):
            assert part["padding"] == ["2px", "2px"] and nodes[label+1+j]["label"] == part["text"]
            box = part["box"].copy()
            box["x"] += 2
            box["width"] -= 4
            targets.append((dict(part, box=box), label+1+j))
    else:
        targets.append((title, label))
    end = label + 2 + int(pair)
    name = " ".join(part["text"] for part in parts if part["name"].endswith(("__primaryText", "__secondaryText")))
    if parts[-1]["tag"] == "svg":
        targets.extend([(parts[-2], end), (parts[-1], end+1)])
        end += 2
    assert len(targets) == len(parts) + 1
    measured = []
    for part, index in targets:
        item = nodes[index]
        if part["tag"] == "button":
            secondary = part["name"] == "fui-InteractionTagSecondary"
            assert item["role"] == "Button" and item["disabled"] == part["disabled"]
            assert item["label"] == (name+" "+part["label"] if secondary else name)
        elif part["tag"] == "svg":
            assert item["type"] == "div" and not item["role"] and not item["label"]
        actual = edges(item["layoutBounds"])
        measured.append([part["name"], max(abs(a-b) for a,b in zip(actual,edges(part["box"])))])
    return measured, end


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
        toolbar = next(n for n, item in enumerate(nodes) if item["role"] == "Button")
        assert nodes[toolbar]["label"] == "Reverse"
        cursor = toolbar + 3
        for j, rows in enumerate(state["groups"]):
            # The two local directions have an extra wrapper.
            cursor += 1 + int(j > 0)
            assert len(rows) == 18
            for k,row in enumerate(rows):
                assert row["direction"] == [state["direction"], "ltr", "rtl"][j]
                bounds, cursor = geometry(row, nodes, cursor)
                if any(delta > 1 for _, delta in bounds):
                    issues.append([key, i, j, k, "bounds", bounds])
                x, y, w, h = [row["box"][f] for f in ("x","y","width","height")]
                crop = diff.crop(context_bounds(diff.size, scale, (x, y, x+w, y+h), 4))
                count, area = sum(crop.histogram()[9:]), crop.width * crop.height
                probes = [[x+1,y-2],[x+w-1,y+h+2]]
                faces = row["parts"] if row["name"] == "fui-InteractionTag" else [row]
                for face in faces:
                    if face is row or face["tag"] == "button":
                        box = face["box"]
                        probes.append([box["x"] + box["width"]/2, box["y"] + 2])
                        if face["name"] == "fui-InteractionTagSecondary" and face["disabled"]:
                            # Check the disabled stroke separately from the surface.
                            offset = box["width"] - 1 if state["direction"] == "rtl" else 0
                            probes.append([box["x"] + offset, box["y"] + box["height"]/2])
                flat = max(diff.getpixel((round(a*scale), round(b*scale))) for a,b in probes)
                zones.append(dict(name=f"{j+1}.{k+1} {row['name']}",box=[x,y,w,h],probes=probes))
                frame.append(dict(name=row["name"],over8=count,area=area,peak=crop.getextrema()[1],flat=flat,edges=bounds))
                if count*100 > area or flat > 1:
                    issues.append([key,i,j,k,count,area,flat])
        assert cursor == len(nodes)
        case["frames"].append(frame)
    if digest(matrix.root / f"{key}-0.png") != digest(matrix.root / f"{key}-2.png"):
        issues.append([key,"restore"])


def run():
    matrix = VisualMatrix("tags", prefix="tag-direction")
    jobs = [collect(matrix, theme, scale) for theme in ("light", "dark") for scale in (1, 2)]
    results = matrix.run(source="examples/tags/src/Direction.rv")
    for job in jobs:
        compare(matrix, results[job[0]], *job)
    matrix.finish()
    print("Profiles", len(jobs), "issues", len(matrix.report["issues"]))
    return int(bool(matrix.report["issues"]))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    raise SystemExit(run())
