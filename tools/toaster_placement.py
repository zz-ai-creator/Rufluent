"""Compare inline toaster positions in both provider and local directions."""
import json

from PIL import Image, ImageChops

from visual_matrix import VisualMatrix, digest, region_from_crop


ENTRY = "examples/toast/src/Placement.rv"
POSITIONS = {
    "bottom": ["Export ready"],
    "bottom-start": ["Folder shared"],
    "bottom-end": ["Inbox", "Upload"],
    "top-start": ["Connected", "Draft saved"],
    "top-end": ["Event created"],
    "top": ["Update ready"],
}
DIRECTIONS = (("ltr", "ltr"), ("rtl", "rtl"), ("rtl", "ltr"), ("ltr", "rtl"), ("ltr", "ltr"))


def check_reference(state, provider, local):
    assert (state["provider"], state["focus"]) == (provider, "Next")
    assert [group["position"] for group in state["groups"]] == list(POSITIONS)
    ax = [["button", "Next", "", True]] + [["list", "", "", False]] * len(POSITIONS)
    for group in state["groups"]:
        position = group["position"]
        assert group["dir"] == local
        assert [item["title"] for item in group["items"]] == POSITIONS[position]
        x, y, width, height = group["box"]
        assert width == 292 and height == 88 * len(group["items"])
        assert y == (16 if position.startswith("top") else 480-16-height)
        side = position.partition("-")[2]
        if side:
            left = (side == "start") == (provider == "ltr")
            assert x == (20 if left else 1008-20-width)
        else:
            assert x == (1008-width)/2
        for j, item in enumerate(group["items"]):
            boxes = item["boxes"]
            assert boxes["item"] == boxes["toast"] == [x, y+16+88*j, width, 72]
            ax.append(["listitem", item["title"], item["body"], False])
    assert state["ax"] == ax


def collect(matrix, theme, scale):
    key = f"{theme}-{scale}"
    source = matrix.args.reference / f"{key}.json"
    ref = json.loads(source.read_bytes())
    assert (ref["version"], ref["theme"], ref["scale"]) == ("9.75.0", theme, scale)
    assert ref["viewport"] == {"width": 1008, "height": 480}
    states = ref["states"]
    actions = [{"key": "Tab"}]
    for i, (state, directions) in enumerate(zip(states, DIRECTIONS, strict=True)):
        check_reference(state, *directions)
        file = f"{key}-{i}.png"
        assert state["hashes"] == [digest(source.parent/file)] * 5
        actions.extend([{"key": "Enter"}, {"advanceMs": 600}, {"tree": True},
                        {"screenshot": (matrix.root/file).as_posix()}])
    assert states[0] == states[-1]
    matrix.add(key, theme, scale, actions, motion="reduce")
    return key, source, states, actions, scale


def measure(diff, scale, regions, name, box, node, slot):
    x, y, w, h = box
    layout = node["layoutBounds"]
    dx, dy = layout["x"] - x, layout["y"] - y
    delta = max(abs(dx), abs(dy), abs(dx+layout["width"]-w), abs(dy+layout["height"]-h))
    pad = 12 if slot == "toast" else 2
    points = [[x+8, y+h/2], [x+w-8, y+h/2]] if slot == "toast" else []
    flat = [diff.getpixel((round(px*scale), round(py*scale))) for px, py in points]

    def crop(margin):
        return x-margin, y-margin, x+w+margin, y+h+margin

    def pixels(margin):
        return diff.crop(tuple(round(v*scale) for v in crop(margin)))

    regions.append(region_from_crop(name, crop(pad), points, round_at_scale=scale))
    orig = pixels(pad)
    focus = pixels(4)
    return dict(name=name, delta=delta, flat=flat, peak=orig.getextrema()[1],
                over8=sum(orig.histogram()[9:]), area=orig.width*orig.height,
                focusOver8=sum(focus.histogram()[9:]), focusArea=focus.width*focus.height)


def boxes(state, ordered):
    button, = [n for n in ordered if n["role"] == "Button"]
    yield "button", state["button"], button, "button"
    starts = [i for i, n in enumerate(ordered) if n["role"] == "List"]
    for group, start, end in zip(state["groups"], starts, starts[1:]+[len(ordered)], strict=True):
        position = group["position"]
        yield position, group["box"], ordered[start], "list"
        rows = [i for i in range(start+1, end) if ordered[i]["role"] == "ListItem"]
        for item, row in zip(group["items"], rows, strict=True):
            # Newer toasts wrap the surface in a height-transition clip.
            # Keep scoring the surface and its original slots on both trees.
            li = ordered[row]
            first = row + 1
            clip = ordered[first]
            if (clip.get("elementId") or "").startswith("toast-clip-"):
                assert clip["type"] == "div" and clip["role"] is None
                first += 1
            toast, title, name, body, message, text = ordered[first:first+6]
            assert li["label"] == name["label"] == item["title"]
            assert li["description"] == text["label"] == item["body"]
            assert all(n["type"] == "div" for n in (toast, title, body, message))
            for slot, node in (("item", li), ("toast", toast), ("title", title), ("body", body)):
                yield f"{position}-{item['title']}-{slot}", item["boxes"][slot], node, slot


def compare(matrix, result, key, source, states, actions, scale):
    assert result["behavior"] == "rust" and not result["requiresVm"]
    assert all(s["ok"] and s["action"] in a for s, a in zip(result["steps"], actions, strict=True))
    trees = [s["elements"] for s in result["steps"] if s["action"] == "tree"]
    issues = matrix.report["issues"]
    frames = matrix.report["cases"][key] = []
    for i, (state, nodes) in enumerate(zip(states, trees, strict=True)):
        ordered = sorted(nodes, key=lambda n: n["template"])
        semantic = [n for role in ("Button", "List", "ListItem") for n in ordered if n["role"] == role]
        ax = [[n["role"].lower(), n["label"], n["description"] or "", n["focused"]] for n in semantic]
        if ax != state["ax"]:
            issues.append([key, i, "accessibility", ax, state["ax"]])
        assert [n["label"] for n in nodes if n["focused"]] == [state["focus"]]
        ids = [n["id"] for n in semantic]
        if i and ids != frames[0]["ids"]:
            issues.append([key, i, "identity", ids])
        file = f"{key}-{i}.png"
        web = source.parent/file
        with Image.open(web) as a, Image.open(matrix.root/file) as b:
            assert a.size == b.size == (1008*scale, 480*scale)
            red, green, blue = ImageChops.difference(a.convert("RGB"), b.convert("RGB")).split()
        diff = ImageChops.lighter(ImageChops.lighter(red, green), blue)
        viewport = sum(diff.histogram()[9:])
        if viewport*100 > diff.width*diff.height:
            issues.append([key, i, "viewport", viewport])
        regions = matrix.regions(web, scale, source, f"/states/{i}")
        frame = dict(viewport=viewport, ids=ids, regions=[])
        frames.append(frame)
        for name, box, node, slot in boxes(state, ordered):
            area = measure(diff, scale, regions, name, box, node, slot)
            frame["regions"].append(area)
            if (area["delta"] > 1 or max(area["flat"], default=0) > 1
                    or area["over8"]*100 > area["area"] or area["focusOver8"]*100 > area["focusArea"]):
                issues.append([key, i, name, area])
    if digest(matrix.root/f"{key}-0.png") != digest(matrix.root/f"{key}-4.png"):
        issues.append([key, "restore"])


def run():
    matrix = VisualMatrix("toast", prefix="toaster-placement")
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
