"""Check Persona image geometry, names, keyboard exclusion and rendered appearance."""
import hashlib
import json
from pathlib import Path
import sys

from PIL import Image, ImageChops

from mask_matrix import MaskMatrix, execute, parser


def edges(b):
    return b["x"], b["y"], b["x"] + b["width"], b["y"] + b["height"]


def compare(matrix, key, scale, data, reference, fixture):
    root, report = matrix.root, matrix.report
    badges = fixture is not None
    rtl, photos = fixture == "Rtl", fixture == "Photos"
    entries = [s for s in data["steps"] if s["action"] == "inspect"]
    assert len(entries) == 30
    meta = json.loads((reference / (key + ".json")).read_bytes())
    source = reference / (key + ".png")
    assert meta["version"] == "9.75.0"
    assert meta["frames"] == [hashlib.sha256(source.read_bytes()).hexdigest()] * 5
    web, native = [Image.open(p).convert("RGB") for p in (source, root / source.name)]
    assert web.size == native.size == (1100*scale,768*scale)
    diff = ImageChops.difference(web, native)
    diff.save(matrix.out / (key + ".diff.png"))
    r,g,b = diff.split()
    delta = ImageChops.lighter(ImageChops.lighter(r,g),b)
    rows = report["cases"][key] = []
    for i,(row, step) in enumerate(zip(meta["rows"], entries, strict=True)):
        sem = step["semantics"]
        assert sem["role"] == row["role"].replace("img", "Image") and sem["name"] == row["label"]
        assert not sem["focused"] and not sem["accessibilityHidden"]
        error = max(abs(a-b) for a,b in zip(edges(row["icon"]),edges(step["layoutBounds"])))
        if error > 1:
            report["issues"].append([key,i,"geometry",error])
        cell = {"x":220*(i%5),"y":128*(i//5),"width":220,"height":128}
        regions = []
        assert bool(row.get("badge")) == badges
        boxes = [cell,row["icon"],*row["lines"]]
        if badges:
            assert len(row["lines"]) == (2 if photos else 4)
            if rtl:
                assert row["rtl"] and row["initials"] == "LA"
            if photos:
                assert row["rtl"] == (i%5 >= 3) and row["photo"] == (i%5 != 2)
                if row["photo"]:
                    x,y,right,bottom = edges(row["icon"])
                    for part,color in ((0.25,(16,124,16)),(0.75,(209,52,56))):
                        point = (round((x+(right-x)*part)*scale),round((y+(bottom-y)*0.35)*scale))
                        assert web.getpixel(point) == color
                        if native.getpixel(point) != color:
                            report["issues"].append([key,i,"photo",point])
            boxes.append(row["badge"])
        for box in boxes:
            crop = delta.crop(tuple(round(x*scale) for x in edges(box)))
            count = sum(crop.histogram()[9:])
            regions.append([count,crop.getextrema()[1]])
            if count*100 > crop.width*crop.height:
                report["issues"].append([key,i,"pixels",len(regions)-1,count])
        rows.append({"edge":error,"regions":regions})
    print(key, len(data["steps"]), len(report["issues"]), flush=True)


def main():
    p = parser(__doc__)
    group = p.add_mutually_exclusive_group()
    for variant in ("Badges", "Rtl", "Photos"):
        group.add_argument("--" + variant.lower(), action="store_const", dest="fixture", const=variant)
    args = p.parse_args()
    source = Path(f"examples/personas/src/{args.fixture}.rv") if args.fixture else None
    matrix = MaskMatrix("personas", args, source)
    profiles = {}
    for theme in ("light", "dark"):
        for scale in (1, 2):
            key = f"{theme}-{scale}"
            actions = json.loads(Path("examples/personas/test.json").read_bytes())
            actions.append({"screenshot": (matrix.root / (key + ".png")).as_posix()})
            matrix.add(key, theme, scale, actions)
            profiles[key] = scale
    for key, data in matrix.run().items():
        compare(matrix, key, profiles[key], data, args.reference, args.fixture)
    return matrix.finish()


if __name__ == "__main__":
    sys.exit(execute(main))
