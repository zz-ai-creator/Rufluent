from PIL import Image, ImageChops, ImageStat
import json
from pathlib import Path

chrome = Image.open("chrome.png").convert("RGB")
native = Image.open("native.png").convert("RGB")
rows = json.loads(Path("result.json").read_text(encoding="utf-8"))
assert native.size == (240, 160)
scores = []
for i, (index, row) in enumerate((n, r) for n, r in enumerate(rows) if len(r["fonts"]) > 1):
    width = int(row["width"] + 1)
    ref = chrome.crop((8, 8+20*index, 8+width, 28+20*index))
    actual = native.crop((0, 20*i, width, 20*i+20))
    score = sum(ImageStat.Stat(ImageChops.difference(ref, actual)).mean)/3
    scores.append(round(score, 3))
    a, b = [ImageChops.invert(im).getbbox() for im in (ref, actual)]
    print(row["lang"], i, a, b, scores[-1])
    assert a and a == b
    if row["lang"] in ("ja-JP", "ko-KR") and "设计" in row["text"]:
        # A missing-glyph rectangle can occupy exactly the expected advance.
        han = ImageChops.difference(ref, actual).crop((48, 0, 76, 20))
        assert sum(ImageStat.Stat(han).mean)/3 < 10
print("Mixed RGB regions over threshold", sum(score >= 10 for score in scores))
Path("scores.json").write_text(json.dumps(scores), encoding="utf-8")
