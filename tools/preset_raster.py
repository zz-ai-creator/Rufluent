"""Separate exact foreground/background swaps from intermediate glyph edge colors."""
from hashlib import sha256
import json
from pathlib import Path
import re

from PIL import Image, ImageChops


def classify(a, b, foreground, background):
    if a.size != b.size:
        raise ValueError((a.size, b.size))
    colors = {foreground,background}
    swaps = changes = other = 0
    for x,y in zip(a.get_flattened_data(), b.get_flattened_data(), strict=True):
        if x == y:
            continue
        changes += 1
        if x in colors and y in colors:
            swaps += 1
        if any(len(set(value)) != 1 or not min(foreground[0],background[0]) <= value[0] <=
               max(foreground[0],background[0]) for value in (x,y)):
            other += 1
    delta = ImageChops.difference(a,b)
    return dict(changed=changes, solidSwaps=swaps, outsideGrayRange=other,
                bounds=delta.getbbox(), peak=max(v for _,v in delta.getextrema()))


def main():
    root = Path("target/typography")
    source = Path(".local/m10/typography")
    report = {}
    for engine in ("quickjs","v8"):
        matrix = json.loads((root/f"typography-{engine}.json").read_bytes())
        if matrix["engine"] != engine or matrix["version"] != "9.75.0":
            raise ValueError(engine)
        report[engine] = {}
        for key, case in matrix["cases"].items():
            native = root/f"{key}-{engine}.png"
            web = source/f"{key}.png"
            if (case["frames"] != [sha256(web.read_bytes()).hexdigest()]*5 or
                    case["native"] != sha256(native.read_bytes()).hexdigest()):
                raise ValueError(key)
            a,b = [Image.open(f).convert("RGB") for f in (web,native)]
            scale = int(key.split("-")[1])
            samples = {}
            for row in case["rows"]:
                ref = row["reference"]
                box = (0,(ref["y"]-2)*scale,a.width,(ref["y"]+ref["height"]+2)*scale)
                fg = tuple(map(int,re.findall(r"\d+", ref["color"])))
                stats = classify(a.crop(box), b.crop(box), fg, a.getpixel((0,0)))
                if stats["changed"] != row["differentPixels"]:
                    raise ValueError((key,ref["text"]))
                samples[ref["text"]] = stats
            if sum(s["changed"] for s in samples.values()) != case["differentPixels"]:
                raise ValueError("Difference outside measured rows")
            report[engine][key] = samples
    if report["quickjs"] != report["v8"]:
        raise ValueError("Raster results disagree across engines")
    (root/"raster.json").write_bytes(json.dumps(report,indent=2).encode())
    for key, samples in report["quickjs"].items():
        print(key, {n:(s["changed"],s["solidSwaps"],s["outsideGrayRange"],s["peak"])
                    for n,s in samples.items() if s["changed"]})


if __name__ == "__main__":
    main()
