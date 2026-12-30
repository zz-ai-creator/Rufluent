"""Compare interactive rating direction and half-step previews with Chrome."""
import json

from PIL import Image, ImageChops

from visual_matrix import VisualMatrix, digest, region_from_crop


ENTRY = "examples/ratings/src/Direction.rv"
GROUPS = (("Service", 28, 2.5), ("Speed", 20, 1.5), ("Quality", 16, 3.5), ("Support", 28, 3))


def check_groups(groups, provider):
    for group, (label, size, selected), local in zip(groups, GROUPS, (provider, "ltr", "rtl", provider), strict=True):
        assert (group["label"], group["dir"]) == (label, local)
        x, y, w, h = group["box"]
        assert h == size and w == 280 and len(group["items"]) == 5
        for j, item in enumerate(group["items"]):
            start = x + (j * size if local == "ltr" else w - (j+1) * size)
            assert item["box"] == [start, y, size, size]
            count = 1 if label == "Support" else 2
            assert len(item["inputs"]) == count
            for k, radio in enumerate(item["inputs"]):
                value = j + (k+1) / count
                index = k if provider == "ltr" else count-1-k
                assert radio["box"] == [start + index*size/count, y, size/count, size]
                assert radio["label"] == f"{value:g}" and radio["hit"]
                assert radio["checked"] == (value == selected)


def collect(matrix, theme, scale):
    key = f"{theme}-{scale}"
    source = matrix.args.reference / f"{key}.json"
    ref = json.loads(source.read_bytes())
    assert (ref["version"], ref["theme"], ref["scale"]) == ("9.75.0", theme, scale)
    assert ref["viewport"] == {"width": 320, "height": 260}
    states = ref["states"]
    actions = []
    moves = ("Tab", [111, 86], [125, 86], [310, 250], "Enter", [209, 86], [195, 86], [310, 250], "Enter")
    for i, (state, action) in enumerate(zip(states, moves, strict=True)):
        direction = "rtl" if 4 <= i < 8 else "ltr"
        assert (state["dir"], state["action"], state["focus"]) == (direction, action, "Reverse")
        check_groups(state["groups"], direction)
        file = f"{key}-{i}.png"
        assert state["hashes"] == [digest(source.parent/file)] * 5
        actions.extend([{"key" if isinstance(action, str) else "pointerMove": action},
                        {"advanceMs": 300}, {"tree": True}, {"screenshot": (matrix.root/file).as_posix()}])
    for start in (0, 4):
        assert states[start]["hashes"] == states[start+3]["hashes"]
        assert len({s["hashes"][0] for s in states[start:start+3]}) == 3
    assert states[0]["hashes"] == states[-1]["hashes"]
    matrix.add(key, theme, scale, actions, motion="reduce")
    return key, source, states, actions, scale


def pairs(groups, nodes):
    stars = (n for n in nodes if n["type"] == "span" and not n["label"])
    radios = (n for n in nodes if n["role"] == "Radio")
    for group, root in zip(groups, (n for n in nodes if n["role"] == "RadioGroup"), strict=True):
        name = group["label"]
        assert root["label"] == name
        yield name, group, root
        for i, item in enumerate(group["items"]):
            yield f"{name}-item-{i+1}", item, next(stars)
            for radio in item["inputs"]:
                node = next(radios)
                assert (node["label"], node["checked"]) == (radio["label"], radio["checked"])
                yield f"{name}-radio-{radio['label']}", radio, node
    assert not list(stars) and not list(radios)


def measure(diff, scale, regions, label, expected, node):
    x, y, w, h = expected["box"]
    b = node["layoutBounds"]
    dx, dy = b["x"] - x, b["y"] - y
    delta = max(abs(dx), abs(dy), abs(dx+b["width"]-w), abs(dy+b["height"]-h))
    bounds = x-4, y-4, x+w+4, y+h+4
    regions.append(region_from_crop(label, bounds, [], round_at_scale=scale))
    padded = diff.crop(tuple(round(v*scale) for v in bounds))
    exact = diff.crop(tuple(round(v*scale) for v in (x, y, x+w, y+h)))
    return dict(name=label, delta=delta, peak=padded.getextrema()[1],
                over8=sum(padded.histogram()[9:]), area=padded.width*padded.height,
                innerOver8=sum(exact.histogram()[9:]), innerArea=exact.width*exact.height)


def compare(matrix, result, key, source, states, actions, scale):
    assert result["behavior"] == "rust" and not result["requiresVm"]
    assert all(step["ok"] and step["action"] in action for step, action in zip(result["steps"], actions, strict=True))
    trees = [step["elements"] for step in result["steps"] if step["action"] == "tree"]
    issues = matrix.report["issues"]
    frames = matrix.report["cases"][key] = []
    hashes = []
    for i, (state, nodes) in enumerate(zip(states, trees, strict=True)):
        assert [n["label"] for n in nodes if n["focused"]] == [state["focus"]]
        file = f"{key}-{i}.png"
        web = source.parent/file
        hashes.append(digest(matrix.root/file))
        with Image.open(web) as a, Image.open(matrix.root/file) as b:
            assert a.size == b.size == (320*scale, 260*scale)
            red, green, blue = ImageChops.difference(a.convert("RGB"), b.convert("RGB")).split()
        diff = ImageChops.lighter(ImageChops.lighter(red, green), blue)
        viewport = sum(diff.histogram()[9:])
        if viewport*100 > diff.width*diff.height:
            issues.append([key, i, "viewport", viewport])
        regions = matrix.regions(web, scale, source, f"/states/{i}")
        frame = dict(viewport=viewport, regions=[])
        frames.append(frame)
        for label, expected, node in pairs(state["groups"], nodes):
            area = measure(diff, scale, regions, label, expected, node)
            frame["regions"].append(area)
            if (area["delta"] > 1 or area["over8"]*100 > area["area"]
                    or area["innerOver8"]*100 > area["innerArea"]):
                issues.append([key, i, label, area])
    if hashes[0] != hashes[3] or hashes[0] != hashes[-1] or hashes[4] != hashes[7]:
        issues.append([key, "restore"])


def run():
    matrix = VisualMatrix("ratings", prefix="rating-direction")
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
