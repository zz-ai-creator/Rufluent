"""Account for every RGB difference by location without deciding its cause."""
from pathlib import Path
import json

from PIL import Image, ImageChops, ImageDraw

from card_contract import edges, reference
from evidence import digest

REGIONS = ("outside", "surface", "content", "preview", "logo")


def classify(web, native, boxes, scale):
    if web.size != native.size or web.size != (400*scale,480*scale):
        raise ValueError("Unexpected Card image size")
    mask = Image.new("L", web.size)
    draw = ImageDraw.Draw(mask)
    for group, rects in (("surface",boxes["cards"]), ("content",boxes["content"].values()),
                         ("preview",boxes["preview"]), ("logo",boxes["logo"])):
        for rect in rects:
            x,y,r,b = [round(v*scale) for v in edges(rect)]
            draw.rectangle((x,y,r-1,b-1), fill=REGIONS.index(group))
    diff = ImageChops.difference(web, native)
    red,green,blue = diff.split()
    changed = ImageChops.lighter(ImageChops.lighter(red,green),blue).point(lambda n: 255 if n else 0)
    return dict(zip(REGIONS,mask.histogram(mask=changed)[:len(REGIONS)],strict=True))


def main():
    root = Path("target/cards")
    sources = [Path("tools/card_pixels.py"),Path("tools/card_contract.py"),Path("target/cards-react.json")]
    baseline = reference()
    results = {}
    for engine in ("quickjs","v8"):
        report = Path("target/cards-"+engine+".json")
        sources.append(report)
        cases = json.loads(report.read_bytes())["cases"]
        for key,case in baseline["cases"].items():
            web = root/(key+".png")
            native = root/(key+"-"+engine+".png")
            if digest(web)!=case["hashes"][0] or digest(native)!=cases[key]["image"]:
                raise ValueError("Unverified capture "+key)
            counts = classify(Image.open(web).convert("RGB"),Image.open(native).convert("RGB"),
                              case["boxes"],int(key[-1]))
            if sum(counts.values())!=cases[key]["changedPixels"]:
                raise ValueError("Incomplete Card region counts")
            results[engine+"-"+key] = counts
            print(engine,key,counts)
    report = dict(sources={p.as_posix():digest(p) for p in sources},cases=results)
    Path("target/card-pixels.json").write_bytes((json.dumps(report,indent=2)+"\n").encode())
    return int(any(sum(counts.values()) for counts in results.values()))


if __name__ == "__main__":
    raise SystemExit(main())
