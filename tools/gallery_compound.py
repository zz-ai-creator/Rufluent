"""Score both CompoundButtons across four-profile Gallery matrices.

See docs/gallery-compound.md for capture and recheck commands.
"""

import argparse
import hashlib
import json
from pathlib import Path
import sys

from PIL import Image, ImageChops

PROFILES = ("light-1", "light-2", "dark-1", "dark-2")
LABELS = ("Increment Add one", "Restricted Read only")


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def edges(box):
    x, y = box["x"], box["y"]
    return x, y, x + box["width"], y + box["height"]


def error(expected, actual, dx, dy):
    offsets = (dx, dy, dx, dy)
    return max(abs(a + d - b) for a, b, d in zip(edges(expected), edges(actual), offsets))


def pixels(diff, item, scale):
    x, y, r, b = edges(item["box"])
    rect = tuple(round(v * scale) for v in (x - 4, y - 4, r + 4, b + 4))
    assert 0 <= rect[0] < rect[2] <= diff.width and 0 <= rect[1] < rect[3] <= diff.height
    region = diff.crop(rect)
    hist = region.histogram()
    cx, cy = (x + r) / 2, (y + b) / 2
    probes = [(x, cy), (r - 1 / scale, cy), (cx, y), (cx, b - 1 / scale), (cx, y + 5)]
    if item["icon"]:
        a, t, c, h = edges(item["icon"])
        probes.append(((a + c) / 2, (t + h) / 2))
    peak = max(diff.getpixel((round(u * scale), round(v * scale))) for u, v in probes)
    return dict(flat=peak, changed=sum(hist[1:]), over8=sum(hist[9:]), peak=region.getextrema()[1],
                area=region.width * region.height)


def measure(tree, layout, web, native, scale):
    nodes = tree["elements"]
    buttons = []
    for label in LABELS:
        node, = [n for n in nodes if n["role"] == "Button" and n["label"] == label]
        buttons.append(node)
    # Anchor on the enclosing row, never on either button or any text ink.
    start = nodes.index(buttons[0])
    assert start > 0 and nodes[start-1]["type"] == "div"
    row = nodes[start-1]["layoutBounds"]
    dx, dy = (row[k] - layout["row"][k] for k in ("x", "y"))
    assert web.size == (562 * scale, 88 * scale) and native.size == (880 * scale, 640 * scale)
    left, top = round(dx * scale), round(dy * scale)
    assert 0 <= left <= native.width - web.width and 0 <= top <= native.height - web.height
    crop = native.crop((left, top, left + web.width, top + web.height))
    red, green, blue = ImageChops.difference(web, crop).split()
    diff = ImageChops.lighter(ImageChops.lighter(red, green), blue)
    out = {}
    for button, ref in zip(buttons, layout["buttons"], strict=True):
        label = ref["title"] + " " + ref["subtitle"]
        assert button["label"] == label and not button["accessibilityHidden"]
        assert button["disabled"] == ref["disabled"] == (label == LABELS[1])
        title, = [n for n in nodes if n["text"] == ref["title"]]
        detail, = [n for n in nodes if n["text"] == ref["subtitle"]]
        pos = nodes.index(title)
        assert nodes.index(button) < pos - 1 and nodes[pos+1] == detail
        assert nodes[pos-1]["type"] == "span"
        title_box = dict(ref["content"], height=ref["detail"]["y"] - ref["content"]["y"])
        pairs = dict(row=(layout["row"], row), button=(ref["box"], button["layoutBounds"]),
                     content=(ref["content"], nodes[pos-1]["layoutBounds"]),
                     title=(title_box, title["layoutBounds"]), detail=(ref["detail"], detail["layoutBounds"]))
        if ref["icon"]:
            icon = nodes[pos-2]
            assert icon["type"] == "div" and icon["accessibilityHidden"]
            pairs["icon"] = (ref["icon"], icon["layoutBounds"])
        offsets = {name: error(src, dst, dx, dy) for name, (src, dst) in pairs.items()}
        out[label] = dict(edges=offsets, **pixels(diff, ref, scale))
    return dict(row=row, regions=out)


def check(root, reference):
    trace = root / "matrix.trace.json"
    raw = json.loads(trace.read_bytes())
    assert raw["ok"] and [r["id"] for r in raw["cases"]] == list(PROFILES)
    report = dict(trace=digest(trace), matrix=digest(root / "matrix.json"), profiles={}, issues=[])
    plan = json.loads((root / "matrix.json").read_bytes())
    assert [p["id"] for p in plan] == list(PROFILES)
    for case, job in zip(raw["cases"], plan, strict=True):
        key = case["id"]
        scale = int(key[-1])
        result = case["result"]
        assert case["exitCode"] == 0 and result["ok"] and result["behavior"] == "rust"
        assert not result["requiresVm"] and (result["engine"], result["backend"]) == ("native", "ruvis")
        assert Path(result["entry"]).parts[-4:] == ("apps", "gallery", "src", "App.rv")
        actions = root / (key + ".json")
        assert (job["theme"], job["scale"]) == (key[:-2], scale)
        assert Path(job["scenario"]).resolve() == actions.resolve()
        scenario = json.loads(actions.read_bytes())
        for step, command in zip(result["steps"], scenario, strict=True):
            assert step["ok"] and step["action"] in command
        name = key + "-buttons.png"
        index, = [i for i, a in enumerate(scenario) if Path(a.get("screenshot", "")).name == name]
        assert index > 0 and scenario[index-1] == {"tree": True}
        tree = result["steps"][index-1]
        assert tree["action"] == "tree" and result["steps"][index]["action"] == "screenshot"
        assert (tree["width"], tree["height"], tree["scale"]) == (880, 640, scale)
        png = Path(scenario[index]["screenshot"])
        assert png.resolve() in ((root / name).resolve(), (root / "gallery" / name).resolve())
        inventory = png.parent / "report.json"
        assert json.loads(inventory.read_bytes())[key]["buttons"] == digest(png)
        source = reference / (key + ".json")
        ref = json.loads(source.read_bytes())
        assert ref["version"] == "9.75.0" and ref["theme"] == key[:-2] and ref["scale"] == scale
        image = reference / (key + ".png")
        sha = digest(image)
        assert ref["frames"] == [sha] * 5 and digest(reference / "frames" / (sha + ".png")) == sha
        with Image.open(image) as web, Image.open(png) as native:
            stats = measure(tree, ref["layout"], web.convert("RGB"), native.convert("RGB"), scale)
        stats.update(native=digest(png), web=sha, source=digest(source), scenario=digest(actions))
        report["profiles"][key] = stats
        for label, m in stats["regions"].items():
            for metric, failed in [("edges", max(m["edges"].values()) > 1), ("flat", m["flat"] > 1),
                                   ("pixels", m["over8"] * 100 > m["area"])]:
                if failed:
                    report["issues"].append([key, label, metric])
    return report


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gallery", type=Path, nargs="+")
    parser.add_argument("reference", type=Path)
    args = parser.parse_args()
    # Process one raw matrix at a time so archives do not multiply peak memory.
    reports = {}
    for folder in args.gallery:
        path = str(folder.resolve())
        if path in reports:
            parser.error(f"Repeated Gallery folder {path}")
        try:
            reports[path] = check(folder, args.reference)
        except (AssertionError, OSError, ValueError, TypeError, KeyError, IndexError) as exc:
            parser.error(f"Inconsistent Gallery evidence for {path} ({type(exc).__name__}) {exc}")
    print(json.dumps(reports, indent=2))
    sys.exit(int(any(r["issues"] for r in reports.values())))
