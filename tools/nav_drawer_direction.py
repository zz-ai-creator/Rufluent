"""Compare inline navigation drawers while changing provider direction and traversing by key."""
import argparse
import json
from pathlib import Path

from PIL import Image, ImageChops

from context_matrix import themed_source
from gallery_pixels import regions
from visual_matrix import VisualMatrix, digest


ACTIONS = [None, "Tab", "Enter", "Enter", "Enter", "Tab", "ArrowDown", "End", "Tab", "Tab", "ArrowDown", "Tab"]
FOCUS = [None, "Reverse", "Reverse", "Reverse", "Reverse", "Home", "Reports", "Files", "Profile",
         "Inbox", "People", "Settings"]
DRAWERS = [
    ("Workspace", "Projects", 260, ["Home", "Disabled", "Reports", "Files", "Profile"]),
    ("Team", "Members", 320, ["Inbox", "People", "Tasks", "Settings"]),
]
SIZE = (644, 324)


def check_states(states):
    assert [state["action"] for state in states] == ACTIONS
    assert [state["focus"] for state in states] == FOCUS
    assert states[1]["hashes"] == states[3]["hashes"]
    assert states[2]["hashes"] == states[4]["hashes"]
    for index, state in enumerate(states):
        rtl = index == 2 or index >= 4
        assert state["drawers"] == states[2 if rtl else 0]["drawers"]
        for drawer, (name, title, width, labels) in zip(state["drawers"], DRAWERS, strict=True):
            assert (drawer["name"], drawer["title"], drawer["role"]) == (name, title, "navigation")
            assert drawer["dir"] == ("rtl" if rtl else "ltr")
            assert drawer["box"][2] == width and len(drawer["parts"]) == 3
            left = (name == "Team") != rtl
            assert drawer["border"] == (["1px", "0px"] if left else ["0px", "1px"])
            assert [button["name"] for button in drawer["buttons"]] == labels
            for button in drawer["buttons"]:
                assert button["disabled"] is (button["name"] == "Disabled")
                assert button["current"] == ("page" if button["name"] in ("Home", "People") else "false")


def collect(matrix, theme, scale, motion, *, explicit=False):
    key = f"{theme}-{scale}-{motion}"
    source = matrix.args.reference / f"{key}.json"
    ref = json.loads(source.read_bytes())
    assert ref["version"] == "9.75.0" and (ref["theme"], ref["scale"], ref["motion"]) == (theme, scale, motion)
    states = ref["states"]
    check_states(states)
    actions = []
    for index, state in enumerate(states):
        image = source.parent / f"{key}-{index}.png"
        assert state["hashes"] == [digest(image)] * 5
        if state["action"]:
            actions.append({"key": state["action"]})
        # Let entry and item transitions finish, including on the first frame.
        actions.extend([{"advanceMs": 600}, {"tree": True}, {"screenshot": (matrix.root / image.name).as_posix()}])
    matrix.add(key, "light" if explicit else theme, scale, actions, motion=motion)
    return key, source, states, scale, actions


def marker_box(drawer, button):
    x, y, w, h = button["box"]
    # Fluent places a 4px current marker 2px outside the inline start edge.
    return [x+w+2 if drawer["dir"] == "rtl" else x-6, y+(h-20)/2, 4, 20]


def areas(state):
    yield dict(name="Viewport", box=[0, 0, *SIZE], probes=[[4, 4]])
    for drawer in state["drawers"]:
        name = drawer["name"]
        x, y, w, h = drawer["box"]
        border_x = x if drawer["border"][0] == "1px" else x+w-1
        yield dict(name=name, box=drawer["box"], probes=[[border_x, y+h/2]])
        for kind, part in zip(("Header", "Body", "Footer"), drawer["parts"], strict=True):
            x, y, w, h = part["box"]
            yield dict(name=f"{name} {kind}", box=part["box"], probes=[[x+w/2, y+h/2]])
        yield dict(name=drawer["title"], box=drawer["titleBox"])
        for row in drawer["buttons"]:
            x, y, w, h = row["box"]
            yield dict(name=row["name"], box=row["box"], probes=[[x+w/2, y+h/2]])
            if row["current"] == "page":
                box = marker_box(drawer, row)
                yield dict(name=row["name"]+" indicator", box=box, probes=[[box[0]+2, box[1]+10]])


def difference(a, b):
    r, g, b = ImageChops.difference(a, b).split()
    return ImageChops.lighter(ImageChops.lighter(r, g), b)


def ink(image, header, scale):
    # Ignore the edges shared with the body and the drawer separator.
    x, y, w, h = header
    crop = image.crop(tuple(round(v*scale) for v in (x+2, y+2, x+w-2, y+h-2)))
    background = crop.getpixel((crop.width//2, crop.height//2))
    mask = difference(crop, Image.new("RGB", crop.size, background))
    bounds = mask.point(lambda level: 255 if level > 8 else 0).getbbox()
    if bounds:
        left, top, right, bottom = bounds
        return [x+2+left/scale, y+2+top/scale, (right-left)/scale, (bottom-top)/scale]


def box(node):
    return [node["layoutBounds"][k] for k in ("x", "y", "width", "height")]


def deviation(actual, expected):
    a, b, c, d = actual
    x, y, w, h = expected
    return max(abs(v) for v in (a-x, b-y, c-w, d-h, a+c-x-w, b+d-y-h))


def geometry(state, tree, web, native, scale, issues):
    errors = {}

    def measure(name, actual, expected):
        delta = deviation(actual, expected) if actual is not None else None
        errors[name] = delta
        if delta is None or delta > 1:
            issues.append([name, "layout", actual, expected])

    def check(name, actual, expected):
        if actual != expected:
            issues.append([name, "semantic", actual, expected])

    # Header and footer z-index can change paint order independently of template order.
    nodes = sorted((n for n in tree if n["template"] is not None), key=lambda n: n["template"])
    check("Focus", [n["label"] for n in tree if n["focused"]], [state["focus"]] if state["focus"] else [])
    expected = [("Button", "Reverse", False, None)]
    for drawer in state["drawers"]:
        expected.append(("Navigation", drawer["name"], False, None))
        expected.extend(("Button", r["name"], r["disabled"], r["current"]) for r in drawer["buttons"])
    check("Controls", [(n["role"], n["label"], n["disabled"], n["current"]) for n in nodes if n["role"]],
          expected)
    controls = {n["label"]: i for i, n in enumerate(nodes) if n["role"]}
    for drawer in state["drawers"]:
        name, title = drawer["name"], drawer["title"]
        if name in controls:
            measure(name, box(nodes[controls[name]]), drawer["box"])
        title_nodes = [i for i, n in enumerate(nodes) if n["text"] == title]
        check(title+" count", len(title_nodes), 1)
        header = drawer["parts"][0]
        # Anonymous text fills the header content box. A browser Range measures
        # only the text. Check the line box and the visible ink independently.
        if len(title_nodes) == 1:
            pos = title_nodes[0]
            check(title+" header", nodes[pos-1]["type"], "div")
            measure(name+" Header", box(nodes[pos-1]), header["box"])
            top, right, bottom, left = (float(v.removesuffix("px")) for v in header["padding"].split())
            x, y, w, h = header["box"]
            measure(title+" line", box(nodes[pos]), [x+left, y+top, w-left-right, h-top-bottom])
        glyphs = ink(web, header["box"], scale)
        assert glyphs is not None
        measure(title+" ink", ink(native, header["box"], scale), glyphs)
        for j, row in enumerate(drawer["buttons"]):
            label = row["name"]
            if label not in controls:
                continue
            pos = controls[label]
            if j == 0 or j == len(drawer["buttons"])-1:
                part = 1 if j == 0 else 2
                # Each item has an entry wrapper between the button and part.
                check(label+" container", nodes[pos-2]["type"], "div")
                measure(name+(" Body" if part == 1 else " Footer"), box(nodes[pos-2]), drawer["parts"][part]["box"])
            measure(label, box(nodes[pos]), row["box"])
            text = nodes[pos+1:pos+2]
            check(label+" text", [n["text"] for n in text], [label])
            if text:
                measure(label+" label", box(text[0]), row["text"])
            if row["current"] == "page":
                marker = nodes[pos+2:pos+3]
                check(label+" indicator", [(n["type"], n["accessibilityHidden"]) for n in marker], [("span", True)])
                if marker:
                    measure(label+" indicator", box(marker[0]), marker_box(drawer, row))
    return errors


def compare(matrix, result, key, source, states, scale, actions):
    steps = result["steps"]
    assert result["behavior"] == "rust" and not result["requiresVm"]
    assert all(s["ok"] and s["action"] in a for s, a in zip(steps, actions, strict=True))
    case = matrix.report["cases"][key] = dict(steps=len(steps), frames=[])
    trees = [s["elements"] for s in steps if s["action"] == "tree"]
    for i, (state, tree) in enumerate(zip(states, trees, strict=True)):
        path = source.parent / f"{key}-{i}.png"
        with Image.open(path) as first, Image.open(matrix.root / path.name) as second:
            assert first.size == second.size == tuple(v*scale for v in SIZE)
            web, native = first.convert("RGB"), second.convert("RGB")
        issues = []
        errors = geometry(state, tree, web, native, scale, issues)
        zones = matrix.regions(path, scale, source, f"/states/{i}")
        zones.extend(areas(state))
        metrics = regions(dict(regions=zones, scale=scale), difference(web, native))
        for area in metrics:
            if area["flagged"]:
                issues.append([area["name"], "pixels", area["over8"], area["flatPeak"]])
        matrix.report["issues"].extend([key, i, *issue] for issue in issues)
        case["frames"].append(dict(bounds=errors, regions=metrics))
    if digest(matrix.root / f"{key}-1.png") != digest(matrix.root / f"{key}-3.png"):
        matrix.report["issues"].append([key, "restore"])


def run():
    parser = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    parser.add_argument("--provider", choices=("light", "dark"))
    parser.add_argument("--reduce-only", action="store_true")
    args, rest = parser.parse_known_args()
    matrix = VisualMatrix("nav", rest, prefix="nav-drawer-direction")
    themes = [args.provider] if args.provider else ("light", "dark")
    motions = ["reduce"] if args.reduce_only else ("no-preference", "reduce")
    jobs = [collect(matrix, t, s, m, explicit=bool(args.provider))
            for t in themes for s in (1, 2) for m in motions]
    source = "examples/nav/src/DrawerDirection.rv"
    if args.provider:
        source = themed_source(Path(source), args.provider, root=b'<RFluentProvider class="page">')
    results = matrix.run(source=source)
    for job in jobs:
        compare(matrix, results[job[0]], *job)
    matrix.finish()
    print("Profiles", len(jobs), "issues", len(matrix.report["issues"]))
    return int(bool(matrix.report["issues"]))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    raise SystemExit(run())
