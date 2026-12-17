from PIL import Image, ImageChops, ImageStat
from pathlib import Path
import json

images = [Image.open(name + ".png").convert("RGB") for name in ("chrome", "native")]
assert all(im.size == (220, 960) for im in images)
scores = []
for i, slots in enumerate(json.loads(Path("slots.json").read_text(encoding="utf-8"))):
    for j, slot in enumerate(slots):
        x, y, h = (int(slot[key]) for key in ("x", "y", "height"))
        crops = [im.crop((x, y, 220, y+h)) for im in images]
        a, b = [ImageChops.invert(im).getbbox() for im in crops]
        assert a and b
        diff = ImageChops.difference(*crops).crop((0, 0, a[2], h))
        scores.append(dict(person=i, line=j, expected=a, actual=b,
                           mae=round(sum(ImageStat.Stat(diff).mean)/3, 3),
                           delta=max(abs(u-v) for u,v in zip(a,b))))
Path("scores.json").write_text(json.dumps(scores), encoding="utf-8")
bad = [r for r in scores if r["delta"] > 1]
print("Persona mixed", len(scores), "bounds over 1px", len(bad), bad[:3],
      "RGB over threshold", sum(r["mae"] >= 10 for r in scores))
assert len(scores) == 48 and not bad
