"""Check submenu entrance references against resize and local trigger controls.

The underlying Actions button can show through a translucent submenu.
Keep these checks separate from native scoring. They never mask pixels.
"""
import argparse
import json
from pathlib import Path
import shutil
import tempfile

from PIL import Image, ImageChops

from menu_child_flow import crop
from menu_popup_motion import above_lines, check_reference
from visual_matrix import digest


def check_resize(final, resized):
    assert resized["width"] == 590 and resized["placements"][1] == "top"
    assert final["box"] == resized["panels"][1]["box"]
    assert final["runs"] == resized["runs"][-4:]
    slots = resized["labels"][-3:]
    assert [s["box"] for s in final["labels"]] == [
        slots[0]["box"], slots[1]["box"], resized["subtitle"][0]["box"], slots[2]["box"]]


def background(images, base, opacity):
    """Measure the signed difference between two local directions during a fade."""
    a, b = images
    box = ImageChops.difference(a, b).getbbox()
    bounds, original = base
    if box:
        assert box[0] >= bounds[0] and box[1] >= bounds[1]
        assert box[2] <= bounds[2] and box[3] <= bounds[3]
    if opacity == 1:
        assert box is None
    current = [im.crop(bounds).tobytes() for im in images]
    residual = max(abs((x - y) - (u - v)*(1 - opacity))
                   for x, y, u, v in zip(*current, *original, strict=True))
    return box, residual


def audit(reference, resize):
    results = []
    for theme in ("light", "dark"):
        for scale in (1, 2):
            for mode in (0, 1):
                endpoints = {}
                for motion in ("no-preference", "reduce"):
                    samples = []
                    for local in (mode, 3-mode):
                        key = f"{theme}-{scale}-{motion}-{local}"
                        ref = json.loads((reference / f"{key}.json").read_bytes())
                        check_reference(ref, theme, scale, motion, local, above=True)
                        prior = json.loads((resize / f"{theme}-{scale}-{local}.json").read_bytes())
                        for field in ("theme", "scale", "version", "chrome", "dir", "local"):
                            assert ref[field] == prior[field]
                        check_resize(ref["states"][-1], prior["states"][4])
                        samples.append((key, ref["states"]))
                    for first, second in zip(*(s for _, s in samples), strict=True):
                        assert {k: v for k, v in first.items() if k != "hashes"} == {
                            k: v for k, v in second.items() if k != "hashes"}
                        stage, ms = first["stage"], first["ms"]
                        images = []
                        for (key, _), state in zip(samples, (first, second), strict=True):
                            path = reference / f"{key}-{stage}-{ms}.png"
                            assert [digest(path)]*5 == state["hashes"]
                            with Image.open(path) as image:
                                assert image.size == (590*scale, 360*scale)
                                images.append(image.convert("RGB"))
                        if ms == 0:
                            bounds = ImageChops.difference(*images).getbbox()
                            assert bounds and 247*scale <= bounds[0] and bounds[2] <= 343*scale
                            assert 72*scale <= bounds[1] and bounds[3] <= 104*scale
                            base = bounds, [im.crop(bounds).tobytes() for im in images]
                        box, residual = background(images, base, first["opacity"])
                        changed = []
                        for name, line in above_lines(first):
                            pixels = [crop(im, line, (0, 0), scale).tobytes() for im in images]
                            if pixels[0] != pixels[1]:
                                changed.append(name)
                            if ms == 400:
                                endpoints[stage, name] = pixels
                            elif motion == "reduce" and ms == 1:
                                assert endpoints[stage, name] == pixels
                        results.append(dict(pair=[k for k, _ in samples], stage=stage, ms=ms,
                                            bounds=box, changed=changed, peakResidual=residual))
    return results


def bundle(reference, resize):
    """Keep the two original directories intact and reject ambiguous filenames."""
    out = Path(tempfile.mkdtemp(dir="target/rust", prefix="menu-above-resize-web-")).resolve()
    for root in (reference, resize):
        for source in root.iterdir():
            if source.suffix not in (".json", ".png") or not source.is_file():
                continue
            dest = out / source.name
            if dest.exists():
                raise ValueError(f"Duplicate reference name: {dest.name}")
            shutil.copyfile(source, dest)
            if digest(dest) != digest(source):
                raise ValueError(f"Reference changed: {source}")
    return out


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("resize", type=Path)
    parser.add_argument("--bundle", action="store_true", help="Print the combined reference directory")
    args = parser.parse_args()
    results = audit(args.reference, args.resize)
    print(bundle(args.reference, args.resize) if args.bundle else json.dumps(results, indent=2))
