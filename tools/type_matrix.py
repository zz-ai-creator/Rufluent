"""Shared two-provider typography checks against stable Fluent browser captures."""
import json
from PIL import Image, ImageChops, ImageFilter
from visual_matrix import VisualMatrix, digest


def peak_channel(image):
    r, g, b = image.split()
    return ImageChops.lighter(ImageChops.lighter(r, g), b)


def flat_errors(reference, diff):
    # Select from the browser image only. A displaced stroke must still fail.
    span = ImageChops.difference(reference.filter(ImageFilter.MaxFilter(3)),
                                reference.filter(ImageFilter.MinFilter(3)))
    return ImageChops.multiply(diff, peak_channel(span).point([255] + [0] * 255))


def pair_boxes(elements, selectors):
    """Match both providers by accessible name, checking any wrapper offset."""
    nodes = sorted(elements, key=lambda n: n["id"])
    pairs = []
    for role, label, *relative in selectors:
        offset = relative[0] if relative else 0
        positions = [i + offset for i, n in enumerate(nodes)
                     if (n["role"] or "", n["label"]) == (role, label)]
        assert len(positions) == 2 and all(0 <= i < len(nodes) for i in positions), (role, label)
        if offset:
            assert all(nodes[i]["type"] == "div" for i in positions)
        left, right = sorted((nodes[i]["layoutBounds"] for i in positions), key=lambda b: b["x"])
        assert left["x"] + left["width"] <= right["x"]
        pairs.append((left, right))
    return [box for column in zip(*pairs) for box in column]


def compare(example, prefix, size, roles, boxes):
    matrix = VisualMatrix(example, prefix=prefix)
    refs = {}
    for theme in ("light", "dark"):
        for scale in (1, 2):
            key = f"{theme}-{scale}"
            source = matrix.args.reference / (key + ".json")
            data = json.loads(source.read_bytes())
            assert (data["version"], data["scale"], data["theme"]) == ("9.75.0", scale, theme)
            assert data["hashes"] == [digest(source.with_suffix(".png"))] * 5
            rows = data["rows"]
            assert [r["role"] for r in rows] == roles * 2
            assert all((r["fontFamily"] == "Arial") == (i >= len(roles)) for i, r in enumerate(rows))
            refs[key] = source, scale, rows
            matrix.add(key, theme, scale, [{"tree": True}, {"screenshot": (matrix.root / (key+".png")).as_posix()}])
    results = matrix.run(source=f"examples/{example}/src/Typography.rv")
    issues = matrix.report["issues"]
    for key, (source, scale, rows) in refs.items():
        assert len(results[key]["steps"]) == 2 and all(s["ok"] for s in results[key]["steps"])
        layout = boxes(results[key]["steps"][0]["elements"])
        score_frame(matrix, key, source, scale, size, rows, layout)
    matrix.finish()
    print(len(issues), "issues")
    return int(bool(issues))


def score_frame(matrix, key, source, scale, size, rows, layout):
    issues = matrix.report["issues"]
    png = source.with_suffix(".png")
    with Image.open(png) as web, Image.open(matrix.root / png.name) as native:
        assert web.size == native.size == tuple(v * scale for v in size)
        reference = web.convert("RGB")
        diff = peak_channel(ImageChops.difference(reference, native.convert("RGB")))
    flat = flat_errors(reference, diff)
    regions = matrix.regions(png,scale,source,"/rows")
    assert len(layout) == len(rows)
    samples = matrix.report["cases"][key] = []
    for i,row in enumerate(rows):
        x,y,w,h = box = [row[k] for k in ("x","y","width","height")]
        a = layout[i]
        dx, dy = x - a["x"], y - a["y"]
        delta = max(abs(dx), abs(dy), abs(dx+w-a["width"]), abs(dy+h-a["height"]))
        if delta > 1:
            issues.append([key,i,"geometry",delta])
        regions.append(dict(name=str(i)+"-"+row.get("role", source.stem),box=box,probes=[]))
        area = (max(0, round((x-4)*scale)), max(0, round((y-4)*scale)),
                min(diff.width, round((x+w+4)*scale)), min(diff.height, round((y+h+4)*scale)))
        crop = diff.crop(area)
        over = sum(crop.histogram()[9:])
        fill = flat.crop(tuple(round(n*scale) for n in (x,y,x+w,y+h)))
        flat_count = sum(fill.histogram()[2:])
        samples.append([over,crop.width*crop.height,crop.getextrema()[1],flat_count,fill.getextrema()[1]])
        if flat_count:
            issues.append([key,i,"flat",flat_count,fill.getextrema()[1]])
        if over*100 > crop.width*crop.height:
            issues.append([key,i,row["label"],over])
    if sum(diff.histogram()[9:])*100 > diff.width*diff.height:
        issues.append([key,"viewport",sum(diff.histogram()[9:])])
