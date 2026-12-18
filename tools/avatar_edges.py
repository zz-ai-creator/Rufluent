"""Recheck the original ink-relative samples against shared layout coordinates."""
import json
import math
from pathlib import Path

from PIL import Image
from evidence import digest


def measure(images, web, native, scale, index):
    box = web["box"]
    x = round((box["x"] + box["width"]/2)*scale)
    y = round(box["y"]*scale)
    fixed = [im.getpixel((x,y+scale)) for im in images]
    origin = (144*(index%6)*scale,144*(index//6)*scale)
    points = [(origin[0]+(a+c)//2,origin[1]+b+scale) for a,b,c,d in native["ink"]]
    if [list(im.getpixel(p)) for im,p in zip(images,points)] != native["samples"]:
        raise ValueError("Original sample does not match the capture")
    result = dict(points=points, fixed=fixed)
    if web["radius"]!="10000px":
        return result
    radius = box["width"]*scale/2
    assert radius==16*scale
    # Scan the complete width of the cell above the caption, including exterior pixels.
    distances = []
    outside = 0
    for py in range(origin[1],y+5*scale):
        for px in range(origin[0],origin[0]+144*scale):
            if images[0].getpixel((px,py))==images[1].getpixel((px,py)):
                continue
            distance = abs(math.hypot(px+0.5-x,py+0.5-y-radius)-radius)
            distances.append(distance)
            outside += distance>scale
    result.update(changed=len(distances),maxPhysicalDistance=max(distances,default=0),outside=outside)
    return result


def main():
    root = Path(".local/m10/avatar")
    reference = Path("catalog/avatar-react.json")
    web = json.loads(reference.read_bytes())
    files = [reference,Path("tools/avatar_edges.py")]
    report = dict(cases={},issues=[])
    for engine in ("quickjs","v8"):
        path = Path(f"target/avatar-{engine}/results.json")
        files.append(path)
        data = json.loads(path.read_bytes())
        for key,case in web["cases"].items():
            name = engine+"-"+key
            current = data["cases"][key]
            a,b = root/(key+".png"),path.parent/(key+"-"+engine+".png")
            if case["hashes"]!=[digest(a)]*5 or current["image"]!=digest(b):
                raise ValueError("Capture changed: "+name)
            images = [Image.open(p).convert("RGB") for p in (a,b)]
            rows = []
            for i,(ref,row) in enumerate(zip(case["rows"],current["rows"],strict=True)):
                item = measure(images,ref,row,int(key[-1]),i)
                rows.append(item)
                fill = tuple(map(int,ref["fill"][4:-1].split(",")))
                if item["fixed"]!=[fill,fill] or item.get("outside",0):
                    report["issues"].append([name,i])
            report["cases"][name] = rows
    report["sources"] = {p.as_posix():digest(p) for p in files}
    Path("target/avatar-edges.json").write_bytes((json.dumps(report,indent=2)+"\n").encode())
    print("Shared-coordinate or geometric failures:",len(report["issues"]))
    raise SystemExit(int(bool(report["issues"])))


if __name__=="__main__":
    main()
