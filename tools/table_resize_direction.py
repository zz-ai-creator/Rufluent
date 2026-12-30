"""Check Fluent provider and local direction independently on a resizable header."""
import json
from PIL import Image, ImageChops
from visual_matrix import VisualMatrix, digest, region_from_crop


ENTRY = "examples/tables/src/ResizeDirection.rv"
ROLES = ("Table", "ColumnHeader", "ColumnHeader", "Cell", "Cell", "Separator")
NAMES = ("table", "name", "owner", "document", "author", "handle")
WIDTHS = (180, 180, 200, 195, 200, 180, 180, 180, 180)
RETURNS = ((0, 6), (1, 5), (2, 4), (0, 8))


def check_state(state, index):
    mode, step = divmod(index, len(WIDTHS))
    provider = ("ltr", "rtl", "rtl", "ltr")[mode]
    local = ("ltr", "rtl", "ltr", "rtl")[mode]
    assert (state["provider"], state["local"]) == (provider, local)
    assert state["text"] == ["Name", "Owner", "דוח 2026", "عمر"]
    table, header, owner, title, author, handle = state["boxes"]
    x, _, w, _ = table
    assert w == 400 and header[2] == WIDTHS[step]
    assert header[0] == (x if local == "ltr" else x + w - header[2])
    assert owner[0] == (x + header[2] if local == "ltr" else x)
    assert owner[2] + header[2] == w
    assert title[::2] == header[::2] and author[::2] == owner[::2]
    center = header[0] + (0 if provider == "rtl" else header[2])
    assert handle == [center - 8, header[1], 16, 32]
    active = 1 <= step <= 5
    info = state["handle"]
    assert info["rule"][:3] == (["7px", "8px", "1px"] if provider == "rtl" else ["8px", "7px", "1px"])
    assert info["hover"] == (step == 7) and info["opacity"] == int(active or step == 7)
    assert info["hidden"] == ("false" if active else "true")
    assert info["value"] == f"{header[2]} pixels" and info["label"] == "Resize column"
    assert state["focus"] == ("Resize column" if active else "Resize name")
    setup = ["Shift+Tab", "Enter", "Tab"] if mode else ["Tab", "Tab"]
    if step < 7:
        keys = [setup, ["Enter"], ["ArrowRight"], ["Shift+ArrowLeft"], ["Shift+ArrowRight"],
                ["ArrowLeft"], ["Escape"]][step]
        assert state["actions"] == [{"key": k} for k in keys]
    else:
        point = [center, handle[1] + 16] if step == 7 else [8, 210]
        assert state["actions"] == [{"pointerMove": point}]


def accessible_header(state):
    # Chrome places the DOM width in the column name, not in the separator's AX value.
    active = state["handle"]["hidden"] == "false"
    names = [n["name"] for n in state["ax"] if n["role"] == "columnheader"]
    assert names == ["Name " + state["handle"]["value"] if active else "Name", "Owner"]
    separators = [n for n in state["ax"] if n["role"] == "separator"]
    assert len(separators) == int(active)
    if active:
        separator, = separators
        assert separator["name"] == state["handle"]["label"]
        assert separator["attrs"]["focused"] and separator["attrs"]["valuetext"] == ""
        return names, separator["attrs"]
    return names, None


def collect(matrix, theme, scale):
    key = f"{theme}-{scale}"
    source = matrix.args.reference / f"{key}.json"
    ref = json.loads(source.read_bytes())
    assert (ref["version"], ref["theme"], ref["scale"]) == ("9.75.0", theme, scale)
    assert ref["viewport"] == {"width": 440, "height": 240}
    states = ref["states"]
    assert len(states) == 4 * len(WIDTHS)
    actions = []
    for i, state in enumerate(states):
        check_state(state, i)
        file = f"{key}-{i}.png"
        assert state["hashes"] == [digest(source.parent / file)] * 5
        actions.extend(state["actions"])
        actions.extend([{"advanceMs": 300}, {"tree": True}, {"screenshot": (matrix.root / file).as_posix()}])
    for start in range(0, len(states), len(WIDTHS)):
        for a, b in RETURNS:
            assert states[start+a]["hashes"] == states[start+b]["hashes"]
    matrix.add(key, theme, scale, actions, motion="reduce")
    return key, source, states, actions, scale


def table_nodes(nodes):
    # A positioned separator can paint after the rest of the row.
    cells = [n for n in nodes if n["role"] in ROLES]
    ordered = [n for role in dict.fromkeys(ROLES) for n in sorted(
        (n for n in cells if n["role"] == role), key=lambda n: n["template"])]
    assert tuple(n["role"] for n in ordered) == ROLES
    return ordered


def probes(state, slot):
    x, y, width, height = state["boxes"][slot]
    if slot == 5:
        # An RTL rule ends at the handle center, an LTR rule begins there.
        ink = x + (7 if state["provider"] == "rtl" else 8)
        return [[ink+d, y+height/2] for d in (-1, 0, 1)], []
    if slot in (1, 2):
        margin = []
        if slot == 1 and state["handle"]["hidden"] == "false":
            margin = [[x+width/2, y-1], [x-1, y+height/2], [x+width, y+height/2]]
        return [[x+6, y+5]], margin
    return [], []


def compare(matrix, result, key, source, states, actions, scale):
    assert result["behavior"] == "rust" and not result["requiresVm"]
    steps = result["steps"]
    assert all(step["ok"] and step["action"] in a for step, a in zip(steps, actions, strict=True))
    trees = [step["elements"] for step in steps if step["action"] == "tree"]
    issues = matrix.report["issues"]
    frames = []
    matrix.report["cases"][key] = dict(steps=len(steps), frames=frames)
    for i, (nodes, state) in enumerate(zip(trees, states, strict=True)):
        def check(name, actual, expected):
            if actual != expected:
                issues.append([key, i, name, actual, expected])

        ordered = table_nodes(nodes)
        handle = ordered[-1]
        check("focus", [n["label"] for n in nodes if n["focused"]], [state["focus"]])
        check("name", handle["label"], state["handle"]["label"])
        check("hidden", handle["accessibilityHidden"], state["handle"]["hidden"] == "true")
        check("width", ordered[1]["layoutBounds"]["width"], state["boxes"][1][2])
        names, attrs = accessible_header(state)
        check("column names", [n["label"] for n in ordered[1:3]], names)
        if attrs is not None:
            check("separator value", "" if handle["value"] is None else handle["value"], attrs["valuetext"])
            check("orientation", handle["orientation"], attrs["orientation"])
        file = f"{key}-{i}.png"
        web = source.parent / file
        with Image.open(web) as a, Image.open(matrix.root/file) as b:
            assert a.size == b.size == (440*scale, 240*scale)
            r, g, blue = ImageChops.difference(a.convert("RGB"), b.convert("RGB")).split()
        diff = ImageChops.lighter(ImageChops.lighter(r, g), blue)
        viewport = sum(diff.histogram()[9:])
        if viewport*100 > diff.width*diff.height:
            issues.append([key, i, "viewport", viewport])
        zones = matrix.regions(web, scale, source, f"/states/{i}")
        frame = dict(viewport=viewport, regions=[])
        frames.append(frame)
        for j, (node, box, name) in enumerate(zip(ordered, state["boxes"], NAMES, strict=True)):
            x, y, w, h = box
            b = node["layoutBounds"]
            left, top = b["x"], b["y"]
            delta = max(abs(x-left), abs(y-top), abs(x+w-left-b["width"]), abs(y+h-top-b["height"]))
            if delta > 1:
                issues.append([key, i, name, "geometry", delta])
            interior, margin = probes(state, j)
            values = [diff.getpixel((round(px*scale), round(py*scale))) for px, py in interior + margin]
            if max(values, default=0) > 1:
                issues.append([key, i, name, "flat", values])
            for pad in (2, 4):
                label = f"{name}+{pad}"
                bounds = (x-pad, y-pad, x+w+pad, y+h+pad)
                zone = region_from_crop(label, bounds, interior if pad == 4 else [], round_at_scale=scale)
                if margin and pad == 4:
                    zone["marginProbes"] = [[round(px*scale)/scale, round(py*scale)/scale] for px, py in margin]
                zones.append(zone)
                crop = diff.crop(tuple(round(v*scale) for v in bounds))
                over, area = sum(crop.histogram()[9:]), crop.width*crop.height
                frame["regions"].append(dict(name=label, delta=delta, flat=values, over8=over,
                                             area=area, peak=crop.getextrema()[1]))
                if over*100 > area:
                    issues.append([key, i, label, "pixels", over, area])
    for start in range(0, len(states), len(WIDTHS)):
        for a, b in RETURNS:
            if digest(matrix.root/f"{key}-{start+a}.png") != digest(matrix.root/f"{key}-{start+b}.png"):
                issues.append([key, start+a, "restore", start+b])


def run():
    matrix = VisualMatrix("tables", prefix="table-resize-direction")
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
