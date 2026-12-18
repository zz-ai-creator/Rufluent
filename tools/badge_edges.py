"""Measure both ends of every painted scanline, keeping raw raster differences."""
import json
from pathlib import Path

from PIL import Image, ImageChops
from evidence import digest

root = Path("target/badge")


def silhouette(image, index, scale):
    top = index*40*scale
    area = image.crop((0,top,image.width,top+40*scale))
    mask = ImageChops.difference(area,Image.new("RGB",area.size,area.getpixel((0,0))))
    profile = []
    for y in range(mask.height):
        span = mask.crop((0,y,mask.width,y+1)).getbbox()
        profile.append([span[0],span[2]] if span else None)
    return profile


def main():
    reference = Path("target/badge/badge-react.json")
    web = json.loads(reference.read_bytes())
    paths = [reference,Path("tools/badge_edges.py")]
    report = {"cases":{},"issues":[]}
    for engine in ("quickjs","v8"):
        path = Path("target/badge/badge-"+engine+".json")
        paths.append(path)
        native = json.loads(path.read_bytes())
        for key,case in web["cases"].items():
            scale = int(key[-1])
            a,b = root/(key+".png"),root/(key+"-"+engine+".png")
            if case["hashes"] != [digest(a)]*5 or native["cases"][key]["image"] != digest(b):
                raise ValueError("Different capture " + key)
            images = [Image.open(p).convert("RGB") for p in (a,b)]
            rows = []
            for i,row in enumerate(case["rows"]):
                profiles = [silhouette(im,i,scale) for im in images]
                changes = []
                maximum = 0
                for y,(first,second) in enumerate(zip(*profiles,strict=True)):
                    if first==second:
                        continue
                    changes.append([y,first,second])
                    if first is None or second is None:
                        maximum = max(maximum, images[0].width)
                    else:
                        maximum = max(maximum,abs(first[0]-second[0]),abs(first[1]-second[1]))
                rows.append(dict(radius=row["radius"],visible=any(profiles[0]),changes=changes,
                                 maximum=maximum/scale))
                if maximum>scale:
                    report["issues"].append([engine,key,i,maximum/scale])
            report["cases"][engine+"-"+key] = rows
    report["sources"] = {p.as_posix():digest(p) for p in paths}
    Path("target/badge/badge-edges.json").write_bytes((json.dumps(report,indent=2)+"\n").encode())
    print(len(report["issues"]),report["issues"][:10])
    return int(bool(report["issues"]))


if __name__ == "__main__":
    raise SystemExit(main())
