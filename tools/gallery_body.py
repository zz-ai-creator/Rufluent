"""Rescore the Gallery schedule's message and actions from existing --regions captures."""
from pathlib import Path
import hashlib
import json
import sys
import tempfile

from PIL import Image, ImageChops

if not __debug__:
    raise RuntimeError("Enable assertions")


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def measure(pair, scale, rect):
    x, y, w, h = rect
    pixels = tuple(round(v * scale) for v in (x, y, x + w, y + h))
    assert 0 <= pixels[0] < pixels[2] <= pair.width and 0 <= pixels[1] < pixels[3] <= pair.height
    crop = pair.crop(pixels)
    hist = crop.histogram()
    total = crop.width * crop.height
    over = sum(hist[9:])
    return dict(bounds=pixels, pixels=total, different=total - hist[0], peak=crop.getextrema()[1],
                over8=over, flagged=over * 100 > total)


def compare(web, gallery, out):
    inventory = read(gallery / "report.json")
    cases, issues = {}, []
    for key in ("light-1", "light-2", "dark-1", "dark-2"):
        scale = int(key[-1])
        ref = read(web / (key + ".json"))
        assert (ref["version"], ref["theme"], ref["scale"]) == ("9.75.0", key[:-2], scale)
        path = web / (key + ".png")
        assert ref["frames"] == [digest(path)] * 5
        assert [s["body"]["text"] for s in ref["states"]] == ["", "More actions: Print, Export"]
        with Image.open(path) as im:
            assert im.size == (1192 * scale, 180 * scale)
            reference = im.convert("RGB")
        trees = read(gallery / (key + ".regions.json"))
        for view in ("schedule", "schedule-playing", "teaching", "overflow"):
            name = f"{key}-{view}.png"
            source = gallery / name
            frame = trees[name]
            assert digest(source) == frame["sha256"] == inventory[key][view]

            def button(label):
                node, = [row for row in frame["nodes"] if row["type"] == "button" and row["label"] == label]
                return node["layoutBounds"]

            state = ref["states"][int(view == "overflow")]
            # Anchor above the content under test. Never align to the moving footer.
            left = button("How to prepare")["x"] - (state["body"]["x"] - state["panel"]["x"])
            more = button("More 2")
            top = more["y"] + more["height"] + 4
            x = state["panel"]["x"]
            y = state["more"]["y"] + state["more"]["height"] + 4
            assert all(n == round(n) for n in (left, top, x, y))

            def strip(image, x0, y0):
                box = tuple(round(v * scale) for v in (x0, y0, x0 + 596, y0 + 116))
                assert min(box) >= 0 and box[2] <= image.width and box[3] <= image.height
                return image.crop(box)

            with Image.open(source) as im:
                assert im.size == (880 * scale, 640 * scale)
                actual = strip(im.convert("RGB"), left, top)
            red, green, blue = ImageChops.difference(strip(reference, x, y), actual).split()
            diff = ImageChops.lighter(red, ImageChops.lighter(green, blue))
            regions = {"strip": measure(diff, scale, (0, 0, 596, 116)),
                       "message": measure(diff, scale, (20, 8, 428, 28))}
            edges = {}
            for row in state["buttons"]:
                label = row["text"]
                box = button(label)
                rx, ry = row["x"] - x, row["y"] - y
                dx, dy = box["x"] - left - rx, box["y"] - top - ry
                edge = max(abs(dx), abs(dy), abs(dx + box["width"] - row["width"]),
                           abs(dy + box["height"] - row["height"]))
                edges[label] = edge
                if edge > 1:
                    issues.append([name, label, "edge", edge])
                regions[label] = measure(diff, scale, (max(0, rx - 4), ry - 4,
                                                       row["width"] + 4 + min(rx, 4), row["height"] + 8))
            for label, score in regions.items():
                if score["flagged"]:
                    issues.append([name, label, "pixels", score["over8"]])
            cases[name] = dict(nativeOrigin=[left, top], webOrigin=[x, y], edges=edges, regions=regions,
                               native=frame["sha256"], reference=ref["frames"][0])
    result = dict(cases=cases, issues=issues)
    (out / "report.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(len(cases), "frames", len(issues), "issues")
    return int(bool(issues))


if __name__ == "__main__":
    root = Path("target/rust")
    root.mkdir(parents=True, exist_ok=True)
    output = Path(tempfile.mkdtemp(prefix="gallery-body-", dir=root)).resolve()
    print(output, flush=True)
    sys.exit(compare(Path(sys.argv[1]), Path(sys.argv[2]), output))
