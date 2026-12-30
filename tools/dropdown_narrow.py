"""Compare public width overrides and a keyboard-operated dropdown inside a scroller."""
import hashlib
import json

from PIL import Image, ImageChops

from gallery_pixels import regions
from visual_matrix import VisualMatrix, digest


WIDTHS = (250, 180, 108, 96)
PROFILES = [(theme, scale) for theme in ("light", "dark") for scale in (1, 1.25, 1.5)]
ACTIONS = ["start", "Tab", *(["Enter"]*5), "wheel", *(["Tab"]*4),
           "Enter", "ArrowDown", "Enter", "Enter", "ArrowUp", "Escape"]
TITLES = ["English (system language)", "简体中文（使用系统语言）", "繁體中文（使用系統語言）",
          "日本語（システムの言語）", "한국어 (시스템 언어 사용)"]


def verify_reference(states):
    assert [s["action"] for s in states] == ACTIONS
    for i, state in enumerate(states):
        assert state["scroll"] == (0 if i < 7 else 32)
        controls = state["controls"]
        value = "Auto" if i >= 14 else TITLES[i-1] if 2 <= i <= 5 else TITLES[0]
        assert [c["label"] for c in controls] == [f"Language {w}" for w in WIDTHS]
        assert [c["value"] for c in controls] == [value]*4
        assert [(a["name"], a["value"]) for a in state["ax"] if a["role"] == "combobox"] == [
            (c["label"], value) for c in controls]
        assert [j for j, c in enumerate(controls) if c["focused"]] == ([] if i < 8 else [min(i-8, 3)])
        assert [c["expanded"] for c in controls] == [False]*3+[i in (12, 13, 15, 16)]
        assert [c["active"] for c in controls] == [None]*3+[{
            12: TITLES[0], 13: "Auto", 15: "Auto", 16: TITLES[0]}.get(i)]
        for width, c in zip(WIDTHS, controls, strict=True):
            assert abs(c["root"][2]-width) <= 1
            if width <= 108 and i < 14:
                assert c["scrollWidth"] > c["clientWidth"] > 0
        popup = state["listbox"]
        assert (popup is not None) == controls[-1]["expanded"]
        if popup:
            x, y, w, h = popup["box"]
            assert popup["cssWidth"] == "250px" and abs(w-250) < 0.0001 and h > 0
            assert popup["inside"] == (x >= 0 and y >= 0 and x+w <= 736 and y+h <= 336)
            assert [o["label"] for o in popup["options"]] == [TITLES[0], "Auto"]
            assert [o["selected"] for o in popup["options"]] == [i < 14, i >= 14]


def read_references(matrix):
    """Keep unmarked archives intact. A marked capture identifies the entire batch."""
    profiles = {}
    hashes = {}
    browser = None
    for theme, scale in PROFILES:
        key = f"{theme}-{scale}"
        source = matrix.args.reference / f"{key}.json"
        raw = source.read_bytes()
        reference = json.loads(raw)
        assert reference["version"] == "9.75.0"
        profiles[key] = reference
        if "pixelGrid" not in reference:
            continue
        grid = reference["pixelGrid"]
        if grid not in ("logical", "device") or grid != matrix.args.pixel_grid:
            raise ValueError(f"Reference grid mismatch in {key}. Set --pixel-grid to match the capture")
        version = reference.get("browser")
        if not isinstance(version, str) or not version.strip() or (browser is not None and version != browser):
            raise ValueError(f"Missing or inconsistent browser version in {key}")
        browser = version
        hashes[source.name] = hashlib.sha256(raw).hexdigest()
    if hashes:
        if len(hashes) != len(PROFILES):
            raise ValueError("Cannot mix marked and unmarked dropdown references")
        matrix.report["reference"] = dict(pixelGrid=matrix.args.pixel_grid, browser=browser, hashes=hashes)
    previous = matrix.root / "report.json"
    if matrix.args.recheck and (hashes or previous.exists()):
        if json.loads(previous.read_bytes()).get("reference") != matrix.report.get("reference"):
            raise ValueError("Dropdown reference changed since capture")
    return profiles


def check_reference_files(matrix):
    for name, expected in matrix.report.get("reference", {}).get("hashes", {}).items():
        if digest(matrix.args.reference / name) != expected:
            raise ValueError(f"Dropdown reference changed during scoring: {name}")


def collect(matrix, theme, scale, profiles=None):
    key = f"{theme}-{scale}"
    source = matrix.args.reference / f"{key}.json"
    reference = (profiles if profiles is not None else read_references(matrix))[key]
    states = reference["states"]
    verify_reference(states)
    actions = []
    for i, state in enumerate(states):
        name = f"{key}-{i}.png"
        assert state["hashes"] == [digest(source.parent / name)]*5
        action = state["action"]
        if action == "wheel":
            actions.extend([{"pointerMove": [18, 186]}, {"wheel": {"at": [18, 186], "deltaY": 32}},
                            {"pointerMove": [728, 320]}])
        elif action != "start":
            actions.append({"key": action})
        actions.extend([{"advanceMs": 300}, {"tree": True}, {"screenshot": (matrix.root/name).as_posix()}])
    matrix.add(key, theme, scale, actions, motion="reduce")
    return key, scale, source, states, actions


def box(node):
    return [node["layoutBounds"][k] for k in ("x", "y", "width", "height")]


def compare_tree(tree, state, index, issues):
    errors = {}

    def exact(label, got, wanted):
        if got != wanted:
            issues.append([label, "semantic", got, wanted])

    def layout(label, actual, expected):
        x, y, w, h = actual
        a, b, c, d = expected
        error = max(map(abs, (x-a, y-b, w-c, h-d, x+w-a-c, y+h-b-d)))
        errors[label] = error
        if error > 1:
            issues.append([label, "layout", actual, expected])

    expected_focus = (["Next language"] if 1 <= index <= 7 else
                      [c["label"] for c in state["controls"] if c["focused"]])
    exact("focus", [n["label"] for n in tree if n["focused"]], expected_focus)
    nodes = sorted((n for n in tree if n["template"] is not None), key=lambda n: n["template"])
    combos = [j for j, n in enumerate(nodes) if n["role"] == "ComboBox"]
    exact("comboboxes", [nodes[j]["label"] for j in combos], [c["label"] for c in state["controls"]])
    for pos, c in zip(combos, state["controls"]):
        name = c["label"]
        button = nodes[pos]
        for field in ("label", "value", "expanded", "focused"):
            exact(name+" "+field, button[field], c[field])
        exact(name+" controls", bool(button["controls"]), c["expanded"])
        active = None
        if c["active"]:
            suffix = "auto" if c["active"] == "Auto" else "system"
            active = f"{button['controls']}-{suffix}"
        exact(name+" active", button["activeDescendant"], active)
        for part, j in (("root", pos-1), ("button", pos), ("caption", pos+1), ("arrow", pos+2)):
            layout(name+" "+part, box(nodes[j]), c[part])
        exact(name+" text", nodes[pos+1]["text"], c["value"])
        x, y, w, h = box(button)
        a, b, u, v = box(nodes[pos+2])
        if not (x <= a < a+u <= x+w and y <= b < b+v <= y+h):
            issues.append([name+" arrow containment", "layout", [a,b,u,v], [x,y,w,h]])
    lists = [n for n in nodes if n["role"] == "ListBox"]
    options = [n for n in nodes if n["role"] == "Option"]
    popup = state["listbox"]
    exact("listbox", len(lists), int(bool(popup)))
    expected = popup["options"] if popup else []
    exact("options", [(n["label"], n["selected"]) for n in options],
          [(o["label"], o["selected"]) for o in expected])
    if popup and lists:
        actual = box(lists[0])
        layout("popup", actual, popup["box"])
        x, y, w, h = actual
        if x < 0 or y < 0 or x+w > 736 or y+h > 336:
            issues.append(["viewport fit", "layout", actual, [0, 0, 736, 336]])
        for j, (n, option) in enumerate(zip(options, expected)):
            layout(f"option {j}", box(n), option["box"])
    return errors


def compare(matrix, results, key, scale, source, states, actions):
    result = results[key]
    assert result["behavior"] == "rust" and not result["requiresVm"]
    assert all(step["ok"] and step["action"] in action for step, action in zip(result["steps"], actions, strict=True))
    trees = [step["elements"] for step in result["steps"] if step["action"] == "tree"]
    case = matrix.report["cases"][key] = dict(steps=len(actions), frames=[])
    for i, (state, tree) in enumerate(zip(states, trees, strict=True)):
        issues = []
        errors = compare_tree(tree, state, i, issues)
        path = source.parent / f"{key}-{i}.png"
        with Image.open(path) as a, Image.open(matrix.root/path.name) as b:
            assert a.size == b.size == (736*scale, 336*scale)
            r, g, b = ImageChops.difference(a.convert("RGB"), b.convert("RGB")).split()
        diff = ImageChops.lighter(ImageChops.lighter(r, g), b)
        zones = matrix.regions(path, scale, source, f"/states/{i}")
        zones.append(dict(name="viewport", box=[0, 0, 736, 336], probes=[[4, 4]]))
        for c in state["controls"]:
            x, y, _, _ = c["root"]
            zones.append(dict(name=c["label"], box=c["root"], probes=[[x+5, y+6]]))
            for part in ("caption", "arrow"):
                zones.append(dict(name=c["label"]+" "+part, box=c[part]))
        if state["listbox"]:
            popup = state["listbox"]["box"]
            x, y, w, h = popup
            # Preserve Chrome's own device-pixel rounding separately. The
            # native viewport check in compare_tree always uses exact edges.
            if x < 0 or y < 0 or x+w > 736 or y+h > 336:
                matrix.report.setdefault("referenceIssues", []).append(
                    [key, i, "viewport fit", popup, [0, 0, 736, 336]])
            zones.append(dict(name="popup", box=popup))
            for j, o in enumerate(state["listbox"]["options"]):
                zones.append(dict(name=f"option {j}", box=o["box"]))
        metrics = regions(dict(regions=zones, scale=scale), diff)
        for zone in metrics:
            if zone["flagged"]:
                issues.append([zone["name"], "pixels", zone["over8"], zone["flatPeak"]])
        case["frames"].append(dict(bounds=errors, regions=metrics))
        matrix.report["issues"].extend([key, i, *issue] for issue in issues)


def run():
    matrix = VisualMatrix("dropdowns", prefix="dropdown-narrow")
    profiles = read_references(matrix)
    jobs = [collect(matrix, theme, scale, profiles) for theme, scale in PROFILES]
    results = matrix.run(source="examples/dropdowns/src/Narrow.rv")
    for job in jobs:
        compare(matrix, results, *job)
    check_reference_files(matrix)
    matrix.finish()
    print("Profiles", len(jobs), "issues", len(matrix.report["issues"]))
    return int(bool(matrix.report["issues"]))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    raise SystemExit(run())
