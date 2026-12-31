"""Compare inherited label typography with default, custom and reset providers."""
import json
from PIL import Image, ImageChops
from visual_matrix import VisualMatrix, digest


def label_box(nodes, text, column):
    """Match the measured .fui-Label, whose line box contains the text run."""
    labels = sorted(
        (n for n in nodes if n["role"] == "Label" and n["label"] == text),
        key=lambda n: n["layoutBounds"]["x"],
    )
    assert len(labels) == (1 if text == "Restored" else 2)
    return labels[column]["layoutBounds"]


def run():
    matrix = VisualMatrix("labels", prefix="label-type")
    refs = {}
    for theme in ("light", "dark"):
        for scale in (1, 2):
            key = f"{theme}-{scale}"
            source = matrix.args.reference / (key + ".json")
            data = json.loads(source.read_bytes())
            assert (data["version"], data["scale"], data["theme"]) == ("9.75.0", scale, theme)
            assert data["hashes"] == [digest(source.with_suffix(".png"))] * 5
            rows = data["rows"]
            assert [r["label"] for r in rows] == ["Secondary", "Account", "Settings", "Options", "Shortcuts"]*2 + ["Restored"]
            assert [r["lineHeight"] for r in rows] == [f"{n}px" for n in (16,20,22,16,16,20,24,26,20,20,20)]
            assert all((row["fontFamily"] == "Arial") == (5 <= i < 10) for i,row in enumerate(rows))
            refs[key] = source, scale, rows
            matrix.add(key,theme,scale,[{"tree": True}, {"screenshot": (matrix.root / (key+".png")).as_posix()}])
    results = matrix.run(source="examples/labels/src/Typography.rv")
    issues = matrix.report["issues"]
    for key,(source, scale, rows) in refs.items():
        assert len(results[key]["steps"]) == 2 and all(s["ok"] for s in results[key]["steps"])
        nodes = results[key]["steps"][0]["elements"]
        png = source.with_suffix(".png")
        with Image.open(png) as web, Image.open(matrix.root / png.name) as native:
            assert web.size == native.size == (540*scale,244*scale)
            r,g,b = ImageChops.difference(web.convert("RGB"),native.convert("RGB")).split()
        diff = ImageChops.lighter(ImageChops.lighter(r,g),b)
        regions = matrix.regions(png,scale,source,"/rows")
        samples = matrix.report["cases"][key] = []
        for i,row in enumerate(rows):
            x,y,w,h = box = [row[k] for k in ("x","y","width","height")]
            matches = sorted((n for n in nodes if n.get("text") == row["label"]), key=lambda n:n["layoutBounds"]["x"])
            assert len(matches) == (1 if row["label"] == "Restored" else 2)
            column = int(5 <= i < 10)
            actual = matches[column]["layoutBounds"]
            if row["label"] not in ("Options", "Shortcuts"):
                actual = label_box(nodes, row["label"], column)
            if actual["height"] != float(row["lineHeight"].removesuffix("px")):
                issues.append([key,i,"line-height",actual["height"]])
            if row["label"] == "Options":
                separators = sorted((n for n in nodes if n["role"] == "Separator"), key=lambda n:n["layoutBounds"]["x"])
                assert len(separators) == 2
                actual = separators[int(i >= 5)]["layoutBounds"]
            left,top = actual["x"],actual["y"]
            error = max(abs(x-left),abs(y-top),abs(x+w-left-actual["width"]),abs(y+h-top-actual["height"]))
            if error > 1:
                issues.append([key,i,"geometry",error])
            regions.append(dict(name=str(i)+"-"+row["label"],box=box,probes=[]))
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
