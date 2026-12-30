"""Compare form control type, including field hints and both link roles."""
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


def boxes(elements):
    nodes = sorted(elements, key=lambda n: n["id"])

    def columns(role, label, offset=0):
        hits = [nodes[i + offset] for i, n in enumerate(nodes)
                if (n["role"] or "", n["label"]) == (role, label)]
        assert len(hits) == 2, (role, label)
        if offset:
            assert all(n["type"] == "div" for n in hits)
        return sorted((n["layoutBounds"] for n in hits), key=lambda b: b["x"])

    # Field and hint wrappers precede their labelled children in the tree.
    pairs = [columns("Label", "Format", -2), columns("Select", "Format"),
             columns("", "Choose one", -1), columns("Select", "Small"), columns("Select", "Large")]
    for i in range(3):
        pairs.extend([columns("ComboBox", f"People {i}", -1), columns("ComboBox", f"People {i}")])
    pairs.extend([columns("Link", "Help"), columns("Button", "Details")])
    return [box for column in zip(*pairs) for box in column]


def run():
    matrix = VisualMatrix("fields", prefix="form-type")
    refs = {}
    for theme in ("light", "dark"):
        for scale in (1, 2):
            key = f"{theme}-{scale}"
            source = matrix.args.reference / (key + ".json")
            data = json.loads(source.read_bytes())
            assert (data["version"], data["scale"], data["theme"]) == ("9.75.0", scale, theme)
            assert data["hashes"] == [digest(source.with_suffix(".png"))] * 5
            rows = data["rows"]
            assert [r["role"] for r in rows] == (
                ["fui-Field", "select", "fui-Field__hint", "select", "select"]
                + ["fui-TagPickerControl", "fui-TagPickerButton"] * 3 + ["fui-Link"] * 2
            ) * 2
            assert all((r["fontFamily"] == "Arial") == (i >= 13) for i,r in enumerate(rows))
            refs[key] = source, scale, rows
            matrix.add(key, theme, scale, [{"tree": True}, {"screenshot": (matrix.root / (key+".png")).as_posix()}])
    results = matrix.run(source="examples/fields/src/Typography.rv")
    issues = matrix.report["issues"]
    for key, (source, scale, rows) in refs.items():
        assert len(results[key]["steps"]) == 2 and all(s["ok"] for s in results[key]["steps"])
        png = source.with_suffix(".png")
        with Image.open(png) as web, Image.open(matrix.root / png.name) as native:
            assert web.size == native.size == (628*scale,430*scale)
            reference = web.convert("RGB")
            diff = peak_channel(ImageChops.difference(reference, native.convert("RGB")))
        flat = flat_errors(reference, diff)
        regions = matrix.regions(png,scale,source,"/rows")
        layout = boxes(results[key]["steps"][0]["elements"])
        samples = matrix.report["cases"][key] = []
        for i,row in enumerate(rows):
            x,y,w,h = box = [row[k] for k in ("x","y","width","height")]
            a = layout[i]
            dx, dy = x - a["x"], y - a["y"]
            delta = max(abs(dx), abs(dy), abs(dx+w-a["width"]), abs(dy+h-a["height"]))
            if delta > 1:
                issues.append([key,i,"geometry",delta])
            regions.append(dict(name=str(i)+"-"+row["role"],box=box,probes=[]))
            crop = diff.crop(tuple(round(n*scale) for n in (x-4,y-4,x+w+4,y+h+4)))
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
    matrix.finish()
    print(len(issues), "issues")
    return int(bool(issues))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    raise SystemExit(run())
