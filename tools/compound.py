"""Verify composed button layout, focus, activation sequence and painted states."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import argparse
from visual_matrix import VisualMatrix
from PIL import Image, ImageChops

if not __debug__:
    raise RuntimeError("Enable assertions")
parser = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
modes = parser.add_mutually_exclusive_group()
for flag in ("--icons", "--menu", "--split"):
    modes.add_argument(flag, dest="mode", action="store_const", const=flag)
options, args = parser.parse_known_args()
icons, menu, split = (options.mode == flag for flag in ("--icons", "--menu", "--split"))
suite, samples, phases, width, height = {
    "--split": ("split-buttons", 20, 15, 320, 520),
    "--menu": ("menu-buttons", 7, 10, 320, 400),
    "--icons": ("button-icons", 15, 16, 480, 352),
    "": ("compound", 10, 20, 320, 840),
}[options.mode or ""]
matrix = VisualMatrix(suite, args)
cli, renderer, reference = matrix.args.cli, matrix.args.renderer, matrix.args.reference
root, report = matrix.root, matrix.report


def evidence(filename, args):
    path = root / filename
    if not matrix.args.recheck:
        proc = subprocess.run(args, capture_output=True)
        path.write_bytes(proc.stdout)
        if proc.returncode:
            raise RuntimeError(f"Native check failed. See {path}")
    matrix.files.append(path)
    payload = json.loads(path.read_bytes())
    assert payload["ok"], payload["diagnostics"]
    return payload


def edges(row):
    return row["x"], row["y"], row["x"] + row["width"], row["y"] + row["height"]


def prepare(theme, scale):
    key = f"{theme}-{scale}"
    browser = json.loads((reference / f"{key}.json").read_bytes())
    names, states = browser["names"], browser["states"]
    assert browser["version"] == "9.75.0" and (len(names), len(states)) == (samples, phases)
    if menu:
        assert [len(row["icons"]) for row in states["rest"]["rows"]] == [1, 1, 2, 1, 1, 1, 1]
        assert states["click6"]["events"] == [0, 0, 2, 3, 4, 5]
    actions, starts = [], {}

    def record(name):
        state = states[name]
        history = ("," if icons else "").join(map(str, state["events"]))
        actions.append({"assertVisible": f"Events {history}."})
        starts[name] = len(actions)
        actions.extend({"inspect": label} for label in names)
        actions.append({"screenshot": (root / f"{key}-{name}.png").as_posix()})

    fonts = []
    if split:
        assert states["click19"]["events"] == ["P0","M0","M0","P2","M3","M4","P6","M7"]
        record("rest")
        for keypress, state in [("Tab","main"), ("Enter","save"), ("Tab","menu"),
                                ("Space","open"), ("Enter","close"), ("Tab","brand"), ("Tab","brandMenu")]:
            actions.append({"key": keypress})
            record(state)
        for i in [4, 7, 9, 12, 15, 18, 19]:
            x, y, right, bottom = edges(states["rest"]["rows"][i])
            actions.append({"clickAt": [round((x+right)/2), round((y+bottom)/2)]})
            record(f"click{i}")
        targets = []
    elif menu:
        record("rest")
        for state, keypress in [("focus", "Tab"), ("expanded", "Space"), ("closed", "Enter"), ("small", "Tab")]:
            actions.append({"key": keypress})
            record(state)
        for i in range(2, 7):
            x, y, right, bottom = edges(states["rest"]["rows"][i]["icons"][-1])
            actions.append({"clickAt": [round((x+right)/2), round((y+bottom)/2)]})
            record(f"click{i}")
        targets = []
    elif icons:
        record("rest")
        actions.append({"key":"Tab"})
        record("focus")
        actions.append({"key":"Space"})
        actions.extend({"key":"Tab"} for _ in range(6))
        actions.append({"key":"Enter"})
        record("pin")
        targets = [2,4,7,10,13,14]
    else:
        # The lone Reset caption resolves to the button.
        fonts = [font for label,row in zip(names, states["rest"]["rows"], strict=True)
                 for font in row["fonts"] if font["text"] != label]
        assert len(fonts) == 18
        actions.extend({"inspect": font["text"]} for font in fonts)
        record("rest")
        for state, keys in [("focus", ["Tab"]), ("primary", ["Space","Tab"]),
                            ("locked", ["Enter","Tab"]), ("next", ["Space","Enter","Tab"])]:
            actions.extend({"key": k} for k in keys)
            record(state)
        targets = [0,1,2,3,5,6,9]
    for i in targets:
        row = states["rest"]["rows"][i]
        x, y, r, b = edges(row["icon"] if icons else row)
        point = [round((x+r)/2), round((y+b)/2)]
        actions.append({"pointerMove": point})
        record(f"hover{i}")
        actions.append({"pointerDown": point})
        record(f"press{i}")
        actions.append({"pointerUp": point})
    if not (menu or split):
        record("end")
    assert list(starts) == list(states)
    assert len({"history" in state for state in states.values()}) == 1
    matrix.add(key, theme, scale, actions)
    tree = None
    if icons or menu or split:
        tree = evidence(f"{key}.tree.json", [cli, "tree", "-p", matrix.package, "--engine", "native",
                                             "--ruvis-path", renderer, "--theme", theme, "--scale", str(scale),
                                             "--json"])
    return key, scale, actions, states, names, starts, fonts, tree


def compare(data, key, scale, actions, states, names, starts, fonts, tree):
    assert data["behavior"] == "rust" and not data["requiresVm"]
    steps = data["steps"]
    assert len(steps) == len(actions) and all(s["ok"] for s in steps)
    case = report["cases"][key] = {"steps": len(actions), "maxEdge": 0, "regions": {}}
    if icons or menu or split:
        elements = tree["elements"]
        assert [el["label"] for el in elements if el["role"]] == names
        glyphs = [el for el in elements if el["accessibilityHidden"] and el["type"] == "div"]
        case["iconEdges"] = {}
        expected_icons = [(f"{name}-{index}" if menu or split else name, icon)
                          for name, row in zip(names, states["rest"]["rows"], strict=True)
                          for index, icon in enumerate(row["icons"] if menu or split else [row["icon"]])]
        for (label, icon), glyph in zip(expected_icons, glyphs, strict=True):
            assert not glyph["focused"] and not glyph["role"]
            delta = max(abs(a-b) for a,b in zip(edges(icon), edges(glyph["layoutBounds"])))
            case["iconEdges"][label] = delta
            if delta > 1:
                report["issues"].append([key,"rest",label,"iconLayout",delta])
    case["fonts"] = {}
    for font, step in zip(fonts, steps[:len(fonts)], strict=True):
        style = step["style"]
        case["fonts"][font["text"]] = style
        for prop in ("fontSize", "fontWeight", "lineHeight"):
            if style.get(prop) != font[prop]:
                report["issues"].append([key,font["text"],prop,style.get(prop),font[prop]])
    for phase, state in states.items():
        source = reference/f"{key}-{phase}.png"
        assert state["frames"] == [hashlib.sha256(source.read_bytes()).hexdigest()]*5
        actual, web = (Image.open(path).convert("RGB") for path in (root/source.name, source))
        assert web.size == actual.size == (width*scale, height*scale)
        red, green, blue = ImageChops.difference(actual, web).split()
        diff = ImageChops.lighter(ImageChops.lighter(red, green), blue)
        regions = case["regions"][phase] = []
        zones = matrix.regions(source, scale, reference / f"{key}.json", f"/states/{phase}/frames")
        if "history" in state:
            h = state["history"]
            expected = ("," if icons else "").join(map(str, state["events"]))
            assert h["text"] == f"Events {expected}."
            x, y, right, bottom = edges(h)
            assert 0 <= x < right <= width and 0 <= y < bottom <= height
            zones.append(dict(name="history", box=[x, y, h["width"], h["height"]]))
            text = diff.crop(tuple(round(v * scale) for v in (x, y, right, bottom)))
            for name, area in (("history", text), ("frame", diff)):
                count = sum(area.histogram()[9:])
                if count > area.width * area.height * .01:
                    report["issues"].append([key, phase, name, "pixels", count])
        start = starts[phase]
        for label, row, step in zip(names, state["rows"], steps[start:start+len(names)], strict=True):
            sem = step["semantics"]
            expected_disabled = row["disabled"] or row.get("ariaDisabled") == "true"
            assert (sem["name"], sem["role"], sem["disabled"], sem["accessibilityHidden"]) == (
                label, "Button", expected_disabled, False)
            if menu or split:
                assert sem.get("ariaPressed") is None
                expanded = {None: None, "false": False, "true": True}[row["expanded"]]
                if sem.get("expanded") is not expanded:
                    report["issues"].append([key, phase, label, "expanded", sem.get("expanded"), expanded])
            if icons:
                radius = float(row["radius"].removesuffix("px"))
                if step["style"].get("borderRadius") != radius:
                    report["issues"].append([key,phase,label,"radius",step["style"].get("borderRadius"),radius])
                expected = {None: None, "true": True, "false": False}[row["pressed"]]
                if sem.get("ariaPressed") is not expected:
                    report["issues"].append([key,phase,label,"ariaPressed",sem.get("ariaPressed"),expected])
            if sem["focused"] != row["focus"]:
                report["issues"].append([key,phase,label,"focus",sem["focused"],row["focus"]])
            delta = max(abs(a-b) for a,b in zip(edges(row),edges(step["layoutBounds"])))
            case["maxEdge"] = max(case["maxEdge"], delta)
            if delta > 1:
                report["issues"].append([key,phase,label,"layout",delta])
            x,y,r,b = edges(row)
            region = diff.crop(tuple(round(v*scale) for v in (x-4,y-4,r+4,b+4)))
            hist = region.histogram()
            count = sum(hist[9:])
            cx, cy = round((x+r)*scale/2), round((y+b)*scale/2)
            points = [(round(x*scale),cy),(round(r*scale)-1,cy),
                      (cx,round(y*scale)),(cx,round(b*scale)-1),(cx,round((y+5)*scale))]
            if icons:
                left,top,right,bottom = edges(row["icon"])
                points.append((round((left+right)*scale/2), round((top+bottom)*scale/2)))
            probes = [[(max(px / scale, x) + min((px + 1) / scale, r)) / 2,
                       (max(py / scale, y) + min((py + 1) / scale, b)) / 2] for px, py in points]
            assert [(int(px * scale), int(py * scale)) for px, py in probes] == points
            zones.append(dict(name=label, box=[x, y, row["width"], row["height"]], probes=probes))
            flat = max(diff.getpixel(point) for point in points)
            regions.append([sum(hist[1:]),count,region.getextrema()[1],flat])
            if flat > 1:
                report["issues"].append([key,phase,label,"flat",flat])
            if count > region.width*region.height*.01:
                report["issues"].append([key,phase,label,"pixels",count])
    print(key, len(actions), case["maxEdge"], len(report["issues"]), flush=True)


if split:
    payload = evidence("names.tree.json", [cli, "tree", "-p", matrix.package,
                                           "examples/split-buttons/src/Names.rv", "--engine", "native",
                                           "--ruvis-path", renderer, "--json"])
    buttons = [el for el in payload["elements"] if el["role"]]
    assert all(el["role"] == "Button" for el in buttons)
    assert [el["label"] for el in buttons] == ["Publish", "Publish", "Download", "Download", "Upload", "Upload choices"]
    ids = [button["elementId"] for button in buttons[::2]]
    assert all(ids) and len(set(ids)) == 3
    assert [button.get("labelledBy") for button in buttons[1::2]] == [ids[0], ids[1], None]
    for source, scenario in (("Names", "names"), ("App", "test")):
        result = evidence(f"{scenario}.trace.json", [
            cli, "test", "-p", matrix.package, f"examples/split-buttons/src/{source}.rv",
            "--engine", "native", "--ruvis-path", renderer, "--scenario",
            f"examples/split-buttons/{scenario}.json", "--json"])
        assert len(result["steps"]) == (10 if source == "Names" else 15)
        assert all(step["ok"] for step in result["steps"])

plans = [prepare(theme, scale) for theme in ("light", "dark") for scale in (1, 2)]
results = matrix.run()
for plan in plans:
    compare(results[plan[0]], *plan)
matrix.finish()
sys.exit(int(bool(report["issues"])))
