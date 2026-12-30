"""Check the provider direction of CardPreview logos and floating actions."""
import json
from PIL import Image, ImageChops
from visual_matrix import VisualMatrix, digest, region_from_crop


ENTRY = "examples/cards/src/Corners.rv"
TITLES = ("Project", "Review", "Plan", "Map")


def check_column(cards, provider, local):
    assert tuple(c["name"] for c in cards) == TITLES
    for item, label in zip(cards, ("Pin", None, None, "View"), strict=True):
        assert item["dir"] == local
        boxes = item["boxes"]
        assert set(boxes) == {"card", "preview", "logo"} | ({"action", "button"} if label else set())
        x, y, w, h = boxes["preview"]
        assert boxes["logo"] == [x + (w-44 if provider == "rtl" else 12), y+h-44, 32, 32]
        if label:
            assert item["action"] == label and item["hit"] is True
            x, y, w, h = boxes["card"]
            assert boxes["button"] == boxes["action"] == [x + (4 if provider == "rtl" else w-100), y+4, 96, 32]


def collect(matrix, theme, scale):
    key = f"{theme}-{scale}"
    source = matrix.args.reference / f"{key}.json"
    ref = json.loads(source.read_bytes())
    assert (ref["version"], ref["theme"], ref["scale"]) == ("9.75.0", theme, scale)
    assert ref["viewport"] == {"width": 928, "height": 556}
    states = ref["states"]
    actions = []
    for i, (state, provider) in enumerate(zip(states, ("ltr", "rtl", "ltr"), strict=True)):
        assert (state["dir"], state["focus"], state["action"]) == (provider, "Reverse", "Enter" if i else "Tab")
        for cards, local in zip(state["columns"], (provider, "ltr", "rtl"), strict=True):
            check_column(cards, provider, local)
        file = f"{key}-{i}.png"
        assert state["hashes"] == [digest(source.parent / file)] * 5
        actions.extend([{"key": state["action"]}, {"advanceMs": 300}, {"tree": True},
                        {"screenshot": (matrix.root / file).as_posix()}])
    for field in ("hashes", "columns"):
        assert states[0][field] == states[2][field]
    matrix.add(key, theme, scale, actions, motion="reduce")
    return key, source, states, actions, scale


def measure(diff, scale, regions, label, slot, box, node):
    x, y, w, h = box
    b = node["layoutBounds"]
    dx, dy = b["x"] - x, b["y"] - y
    error = max(abs(dx), abs(dy), abs(dx+b["width"]-w), abs(dy+b["height"]-h))
    probes = []
    if slot in ("preview", "logo"):
        probes = [[x+w/2, y+h/2]]
    flat = [diff.getpixel((round(px*scale), round(py*scale))) for px, py in probes]
    pad = 8 if slot == "card" else 4
    bounds = (x-pad, y-pad, x+w+pad, y+h+pad)
    regions.append(region_from_crop(label, bounds, probes, round_at_scale=scale))
    crop = diff.crop(tuple(round(v*scale) for v in bounds))
    return dict(name=label, delta=error, flat=flat, over8=sum(crop.histogram()[9:]),
                area=crop.width*crop.height, peak=crop.getextrema()[1])


def card_nodes(nodes):
    # The floating action paints last. Follow the template slots, independently of screen position.
    ordered = sorted(nodes, key=lambda n: n["template"])
    starts = [i for i, n in enumerate(ordered) if n["role"] == "Group"]
    assert tuple(ordered[i]["label"] for i in starts) == TITLES * 3
    for start in starts:
        card = ordered[start]
        name = card["label"]
        slots = {"card": card}
        if name in ("Project", "Map"):
            slots["action"], slots["button"] = ordered[start+1:start+3]
            assert slots["button"]["role"] == "Button"
            preview = start + 4
        else:
            preview = start + (3 if name == "Plan" else 1)
        slots["preview"], content, slots["logo"], tile = ordered[preview:preview+4]
        assert slots["preview"]["layoutBounds"] == content["layoutBounds"]
        assert slots["logo"]["layoutBounds"] == tile["layoutBounds"]
        yield slots


def compare(matrix, result, key, source, states, actions, scale):
    assert result["behavior"] == "rust" and not result["requiresVm"]
    steps = result["steps"]
    assert all(step["ok"] and step["action"] in a for step, a in zip(steps, actions, strict=True))
    trees = [step["elements"] for step in steps if step["action"] == "tree"]
    frames = []
    matrix.report["cases"][key] = frames
    issues = matrix.report["issues"]
    for i, (state, nodes) in enumerate(zip(states, trees, strict=True)):
        assert [n["label"] for n in nodes if n["focused"]] == [state["focus"]]
        file = f"{key}-{i}.png"
        web = source.parent / file
        with Image.open(web) as a, Image.open(matrix.root/file) as b:
            assert a.size == b.size == (928*scale, 556*scale)
            red, green, blue = ImageChops.difference(a.convert("RGB"), b.convert("RGB")).split()
        diff = ImageChops.lighter(ImageChops.lighter(red, green), blue)
        viewport = sum(diff.histogram()[9:])
        if viewport*100 > diff.width*diff.height:
            issues.append([key, i, "viewport", viewport])
        regions = matrix.regions(web, scale, source, f"/states/{i}")
        frame = dict(viewport=viewport, regions=[])
        frames.append(frame)
        cards = ((col, item) for col, items in enumerate(state["columns"]) for item in items)
        for (col, item), slots in zip(cards, card_nodes(nodes), strict=True):
            assert slots["card"]["label"] == item["name"]
            if "button" in slots:
                assert slots["button"]["label"] == item["action"]
            for slot, box in item["boxes"].items():
                label = f"{col}-{item['name']}-{slot}"
                area = measure(diff, scale, regions, label, slot, box, slots[slot])
                frame["regions"].append(area)
                if area["delta"] > 1 or max(area["flat"], default=0) > 1 or area["over8"]*100 > area["area"]:
                    issues.append([key, i, label, area])
    if digest(matrix.root/f"{key}-0.png") != digest(matrix.root/f"{key}-2.png"):
        issues.append([key, "restore"])


def run():
    matrix = VisualMatrix("cards", prefix="card-corners")
    jobs = [collect(matrix, theme, scale) for theme in ("light", "dark") for scale in (1, 2)]
    results = matrix.run(source=ENTRY)
    for job in jobs:
        compare(matrix, results[job[0]], *job)
    matrix.finish()
    print("Cases", len(jobs), "issues", len(matrix.report["issues"]))
    return int(bool(matrix.report["issues"]))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    raise SystemExit(run())
