"""Information popup alignment with constrained anchors and two writing directions."""
import json
import math
from PIL import Image, ImageChops
from visual_matrix import VisualMatrix, digest
from context_regions import visible_crop


def edges(box):
    return box['x'], box['y'], box['x'] + box['width'], box['y'] + box['height']


def run():
    matrix = VisualMatrix("info", prefix="info-anchor")
    refs = {}
    for theme in ("light", "dark"):
        for scale in (1, 2):
            key = f"{theme}-{scale}"
            source = matrix.args.reference / (key + ".json")
            web = json.loads(source.read_bytes())
            assert (web["version"], web["theme"], web["scale"]) == ("9.75.0", theme, scale)
            assert len(web["states"]) == 8
            refs[key] = source, scale, web["states"]
            actions = []
            for i, state in enumerate(web["states"]):
                shot = f"{key}-{i}.png"
                assert state["hashes"] == [digest(source.parent / shot)] * 5
                assert state["focus"] and state["name"] == ("ltr" if i < 4 else "rtl") + str(i % 4)
                assert state["button"]["width"] == [24, 16, 48, 24][i % 4]
                assert (state["note"]["y"] > state["button"]["y"]) == (i % 4 == 0)
                actions.extend([{"key": "Tab"}, {"key": "Enter"}, {"advanceMs": 64}, {"tree": True},
                                {"screenshot": (matrix.root / shot).as_posix()}, {"key": "Escape"}, {"advanceMs": 32}])
            matrix.add(key, theme, scale, actions, motion="reduce")
    results = matrix.run(source="examples/info/src/Anchors.rv")
    issues = matrix.report["issues"]
    for key, (source, scale, states) in refs.items():
        steps = results[key]["steps"]
        assert len(steps) == len(states)*7 and all(s["ok"] for s in steps)
        frames = matrix.report["cases"][key] = []
        for i, state in enumerate(states):
            nodes = steps[i*7+3]["elements"]
            button, = [n for n in nodes if n["role"] == "Button" and n["label"] == state["name"]]
            note, = [n for n in nodes if n["role"] == "Note"]
            # The second square is the arrow's one-pixel bleed. Compare
            # the rotated CSS box, independently of the paint bounds.
            squares = [n["layoutBounds"] for n in nodes[nodes.index(note)+1:] if n["type"] == "div"
                       and 0 < n["layoutBounds"]["width"] == n["layoutBounds"]["height"]]
            assert len(squares) == 2
            diamond = min(squares, key=lambda b: b["width"])
            side = diamond["width"] * math.sqrt(2)
            pad = (side - diamond["width"]) / 2
            arrow = dict(x=diamond["x"]-pad, y=diamond["y"]-pad, width=side, height=side)
            assert [n["id"] for n in nodes if n["focused"]] == [note["id"]]
            file = f"{key}-{i}.png"
            with Image.open(source.parent/file) as ref, Image.open(matrix.root/file) as img:
                assert ref.size == img.size == (480*scale, 400*scale)
                r,g,b = ImageChops.difference(ref.convert("RGB"), img.convert("RGB")).split()
            diff = ImageChops.lighter(ImageChops.lighter(r,g), b)
            regions = matrix.regions(source.parent/file, scale, source, f"/states/{i}")
            row = {}
            for name, actual in (("button", button["layoutBounds"]), ("note", note["layoutBounds"]), ("arrow", arrow)):
                box = state[name]
                area = list(edges(box))
                delta = max(abs(x-y) for x,y in zip(edges(actual), area))
                row[name+"Edge"] = delta
                if delta > 1:
                    issues.append([key, i, name, "geometry", delta])
                x,y,X,Y = area
                probes = [[(x+X)/2, y+6], [x+6, (y+Y)/2]] if name == "note" else []
                for a,b in probes:
                    error = diff.getpixel((round(a*scale),round(b*scale)))
                    if error > 1:
                        issues.append([key,i,name,"flat",error])
                regions.append(dict(name=name, box=[box[k] for k in ("x","y","width","height")], probes=probes))
                crop = visible_crop(diff, tuple(round(a*scale) for a in (x-4,y-4,X+4,Y+4)))
                over = sum(crop.histogram()[9:])
                row[name] = [over, crop.width*crop.height, crop.getextrema()[1]]
                if over*100 > crop.width*crop.height:
                    issues.append([key, i, name, "pixels", over])
            row["viewport"] = sum(diff.histogram()[9:])
            if row["viewport"]*100 > diff.width*diff.height:
                issues.append([key, i, "viewport", row["viewport"]])
            frames.append(row)
    matrix.finish()
    print(len(issues), "issues")
    return int(bool(issues))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    raise SystemExit(run())
