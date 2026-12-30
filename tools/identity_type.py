"""Test badges, tags, initials and persona text in nested providers."""
import json
from PIL import Image, ImageChops
from visual_matrix import VisualMatrix, digest


def component_boxes(nodes):
    # Each column repeats the same logical children. Keep the group
    # boundaries explicit so a missing child cannot shift later matches.
    nodes = sorted(nodes, key=lambda n: n["id"])
    boxes = []
    for col, start in enumerate([i for i,n in enumerate(nodes) if n["text"] == "New"]):
        group = nodes[start-1:start+38]
        bounds = [n["layoutBounds"] for n in group]
        assert [n["text"] for n in group if n["text"]] == [
            "New","Active","Red","Green","Blue","Berlin","City",
            "AC","Ada Cole","Account","ER","Emily Roe","Reports",
        ]
        assert col < 2
        boxes.extend([bounds[0], bounds[3]])
        for j in (7,11,15):
            boxes.extend([bounds[j],bounds[j+1]])
        # The two-line tag shares the horizontal padding between lines.
        boxes.append(bounds[19])
        for j in (21,22):
            boxes.append(dict(bounds[j], x=bounds[20]["x"], width=bounds[20]["width"]))
        for j in (23,31):
            boxes.extend([bounds[j],bounds[j+1],bounds[j+5],bounds[j+7]])
    assert len(boxes) == 38
    return boxes


def run():
    matrix = VisualMatrix("personas", prefix="identity-type")
    refs = {}
    for theme in ("light", "dark"):
        for scale in (1, 2):
            key = f"{theme}-{scale}"
            source = matrix.args.reference / (key + ".json")
            data = json.loads(source.read_bytes())
            assert (data["version"], data["scale"], data["theme"]) == ("9.75.0", scale, theme)
            assert data["hashes"] == [digest(source.with_suffix(".png"))] * 5
            rows = data["rows"]
            assert len(rows) == 38 and [r["label"] for r in rows[:19]] == [r["label"] for r in rows[19:]]
            refs[key] = source, scale, rows
            matrix.add(key, theme, scale, [{"tree": True}, {"screenshot": (matrix.root / (key+".png")).as_posix()}])
    results = matrix.run(source="examples/personas/src/Typography.rv")
    issues = matrix.report["issues"]
    for key, (source, scale, rows) in refs.items():
        assert len(results[key]["steps"]) == 2 and all(s["ok"] for s in results[key]["steps"])
        layout = component_boxes(results[key]["steps"][0]["elements"])
        png = source.with_suffix(".png")
        with Image.open(png) as web, Image.open(matrix.root / png.name) as native:
            assert web.size == native.size == (540*scale,364*scale)
            r,g,b = ImageChops.difference(web.convert("RGB"),native.convert("RGB")).split()
        diff = ImageChops.lighter(ImageChops.lighter(r,g),b)
        regions = matrix.regions(png,scale,source,"/rows")
        samples = matrix.report["cases"][key] = []
        for i,row in enumerate(rows):
            x,y,w,h = box = [row[k] for k in ("x","y","width","height")]
            left,top,width,height = [layout[i][k] for k in ("x","y","width","height")]
            error = max(abs(x-left),abs(y-top),abs(x+w-left-width),abs(y+h-top-height))
            if error > 1:
                issues.append([key,i,"geometry",error])
            regions.append(dict(name=str(i)+"-"+row["role"],box=box,probes=[]))
            crop = diff.crop(tuple(round(n*scale) for n in (x-4,y-4,x+w+4,y+h+4)))
            over = sum(crop.histogram()[9:])
            samples.append([over,crop.width*crop.height,crop.getextrema()[1]])
            if over*100 > crop.width*crop.height:
                issues.append([key,i,row["label"],over])
        if sum(diff.histogram()[9:])*100 > diff.width*diff.height:
            issues.append([key,"viewport",sum(diff.histogram()[9:])])
    matrix.finish()
    print(len(issues), "issues")
    return int(bool(issues))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    raise SystemExit(run())
