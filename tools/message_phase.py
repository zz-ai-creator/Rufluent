"""Read component-independent edge coverage in physical pixels."""
import hashlib
import json
import sys
from pathlib import Path

from PIL import Image


def single(folder, index):
    rows = {}
    for record in index["results"]:
        s, i = record["scale"], record["i"]
        path = folder / record["shot"]
        assert record["hashes"] == [hashlib.sha256(path.read_bytes()).hexdigest()] * 5
        r = record["rect"]
        assert abs((r["top"]-206)*s - i/20) < .001 and r["height"] == 36
        with Image.open(path) as frame:
            p = frame.convert("RGB")
        x = 50*s
        background = p.getpixel((x, 244*s))[0]
        assert background == 41
        rows[s, i, record["hint"]] = [p.getpixel((x, y))[0]-background
                                       for y in (206*s, 242*s-1, 242*s)]
    assert len(rows) == 80
    residuals = {}
    for s in (1, 2):
        errors = []
        for i in range(1, 20):
            f = i / 20
            first, before, last = rows[s, i, "auto"]
            top, _, bottom = rows[s, i, "transform,opacity"]
            errors.append([top-round((1-f)*first), bottom-round(f*(before if f < .5 else last))])
        residuals[s] = errors
        print(s, "single layer peak", [max(map(abs, values)) for values in zip(*errors)])
    (folder / "residuals.json").write_text(json.dumps(residuals, indent=2))


def read(folder):
    index = json.loads((folder / "index.json").read_bytes())
    if "results" in index:
        return single(folder, index)
    rows = {}
    residuals = {}
    for record in index["records"]:
        s, text = record["scale"], record["text"]
        path = folder / record["shot"]
        assert record["hashes"] == [hashlib.sha256(path.read_bytes()).hexdigest()] * 5
        image = Image.open(path).convert("RGB")
        assert image.size == (680*s, 440*s)
        if text:
            # Rows 7 and 9 differ only by the promotion hint. Sample the last
            # two ordinary rows to predict the trailing edge of the layer.
            errors = []
            for i in range(21):
                f = i / 20
                x = (16 + 32*i)*s
                def at(row, y):
                    return image.getpixel((x, 44*row*s + y))[0]
                leading = (1-f) * at(9, 2*s)
                trailing = f * ((1-f)*at(9, 38*s-1) + f*at(9, 38*s))
                errors.append([at(7, 2*s)-round(leading), at(7, 38*s)-round(trailing)])
            residuals[s] = errors
            print(s, "edge model peak", max(abs(e) for pair in errors for e in pair))
        for j in range(10):
            key = f"{s}-{text}-{j}"
            assert key not in rows
            rows[key] = [[image.getpixel(((16+32*i)*s, (44*j+y)*s))[0] for y in (2, 38)]
                         for i in range(21)]
    assert len(rows) == 40
    for s in (1, 2):
        for j in (1, 7, 9):
            print(s, j, "phase 0.4", *(rows[f"{s}-{text}-{j}"][8] for text in (False, True)))
    (folder / "residuals.json").write_text(json.dumps(residuals, indent=2))
    (folder / "samples.json").write_text(json.dumps(rows, indent=2))


if __name__ == "__main__":
    read(Path(sys.argv[1]))
