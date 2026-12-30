"""Compare settled, individually paged auto-size cards with a changing width and direction."""
import json

from PIL import Image, ImageChops

from gallery_pixels import regions
from visual_matrix import VisualMatrix, digest, static_template_order

ACTIONS = ["start", "Tab", "Tab", "ArrowRight", "Enter", 348, 408, "Shift+Tab", "Shift+Tab",
           "Enter", "Tab", "Tab", "ArrowLeft", "Enter", 348, 408, "End", "Enter", "Home", "Enter"]
NAMES = ["One", "Two", "Three", "Four"]
WIDTHS = [148, 184, 212, 172]


def extent(box):
    x, y, w, h = (box[k] for k in ("x", "y", "width", "height"))
    return x, y, w, h, x+w, y+h


def intersection(box, viewport):
    x, y, _, _, r, b = extent(box)
    left, top, _, _, right, bottom = extent(viewport)
    a, c, u, v = max(left, x), max(top, y), min(right, r), min(bottom, b)
    return [a, c, u-a, v-c] if u > a and v > c else None


def reference(path):
    page = json.loads(path.read_bytes())
    assert page["version"] == "9.75.0" and page["browser"].startswith("159.")
    states = page["states"]
    assert [s["action"] for s in states] == ACTIONS
    for i, state in enumerate(states):
        assert state["dir"] == ("ltr" if i < 9 else "rtl")
        assert state["width"] == (348 if i in (5, 14) else 408)
        assert state["hashes"] == [digest(path.with_name(f"{path.stem}-{i}.png"))] * 5
        assert len(state["boxes"]) == 18
        cards = [b for b in state["boxes"] if b["role"] == "tabpanel"]
        assert [b["label"] for b in cards] == NAMES
        assert [b["width"] for b in cards] == WIDTHS
        for a, b in zip(cards, cards[1:]):
            left, right = sorted((a, b), key=lambda n: n["x"])
            assert abs(right["x"]-left["x"]-left["width"]-12) < .001
        assert all(c["hidden"] == str(c["inert"]).lower() for c in cards)
        visible = [c["label"] for c in cards if not c["inert"]]
        assert sorted(visible) == sorted(n["name"] for n in state["ax"] if n["role"] == "tabpanel")
    return states


def scores(matrix, path, scale, data, commands, states):
    assert data["behavior"] == "rust" and not data["requiresVm"]
    assert all(step["ok"] and [step["action"]] == list(cmd)
               for cmd, step in zip(commands, data["steps"], strict=True))
    key = path.stem
    case = matrix.report["cases"][key] = dict(steps=len(commands), frames=[])
    trees = [s["elements"] for s in data["steps"] if s["action"] == "tree"]
    for i, (state, nodes) in enumerate(zip(states, trees, strict=True)):
        nodes = static_template_order(nodes)
        errors = {}
        issues = []
        history = [n["label"] for n in nodes if (n["label"] or "").startswith("History ")]
        if history != [state["history"]]:
            issues.append(["events", history, state["history"]])
        for role in ("Button", "Group", "Region", "TabPanel", "TabList", "Tab"):
            actual = sorted((n["label"], n["focused"], n["disabled"], n["selected"] if role == "Tab" else None)
                            for n in nodes if n["role"] == role and not n["accessibilityHidden"])
            expected = sorted((n["name"], n["attrs"].get("focused", False), n["attrs"].get("disabled", False),
                               n["attrs"]["selected"] if role == "Tab" else None)
                              for n in state["ax"] if n["role"] == role.lower())
            if actual != expected:
                issues.append([role, actual, expected])

        def named(label):
            return [n for n in nodes if n["label"] == label and n["role"]]

        def neighbor(label, delta):
            ids = {n["template"] + delta for n in named(label)}
            return [n for n in nodes if n["template"] in ids]

        web = path.with_name(f"{key}-{i}.png")
        zones = matrix.regions(web, scale, path, f"/states/{i}")
        width = state["width"]
        zones.append(dict(name="window", box=[0, 0, width, 300], probes=[[4, 4], [width-4, 296]]))
        viewport, = [b for b in state["boxes"] if b["cls"] == "fui-CarouselViewport"]
        for j, box in enumerate(state["boxes"]):
            cls = box["cls"]
            label = box["label"]
            name = f"{j}-{cls}"
            if cls == "fui-Button":
                targets = named("Switch")
            elif cls == "fui-CarouselViewport":
                targets = neighbor("Periods", -1)
            elif cls == "fui-CarouselNavContainer":
                targets = neighbor("Previous", -1)
            elif cls == "fui-CarouselButton__icon":
                targets = neighbor(state["boxes"][j-1]["label"], 1)
            else:
                assert label
                targets = named(label)
            cropped = cls in ("fui-CarouselCard", "fui-CarouselSlider")
            area = intersection(box, viewport) if cropped else extent(box)[:4]
            if area:
                zone = dict(name=name, box=area)
                if cls == "fui-CarouselCard":
                    x, y, w, _ = area
                    zone["probes"] = [[x+w/2, y+8]]
                zones.append(zone)
            if not targets and not area:
                # Fully clipped cards are absent from the host tree. AX is checked above.
                continue
            if len(targets) != 1:
                issues.append([name, "count", len(targets)])
                continue
            actual = targets[0]["bounds"]
            error = max(abs(a-b) for a, b in zip(extent(actual), extent(box)))
            errors[name] = error
            if error > 1:
                issues.append([name, "geometry", actual, box])

        with Image.open(web) as a, Image.open(matrix.root/web.name) as b:
            assert a.size == b.size == (width*scale, 300*scale)
            r, g, blue = ImageChops.difference(a.convert("RGB"), b.convert("RGB")).split()
        diff = ImageChops.lighter(r, ImageChops.lighter(g, blue))
        metrics = regions(dict(regions=zones, scale=scale), diff)
        for zone in metrics:
            if zone["flagged"]:
                issues.append([zone["name"], "pixels", zone["over8"], zone["flatPeak"]])
        matrix.report["issues"].extend([key, i, *issue] for issue in issues)
        case["frames"].append(dict(bounds=errors, regions=metrics))


def run():
    matrix = VisualMatrix("carousel", prefix="carousel-widths")
    jobs = {}
    hashes = {}
    for theme in ("light", "dark"):
        for scale in (1, 2):
            key = f"{theme}-{scale}"
            path = matrix.args.reference / (key+".json")
            hashes[key] = digest(path)
            states = reference(path)
            commands = []
            for i, action in enumerate(ACTIONS):
                if isinstance(action, int):
                    commands.append({"setViewport": {"width": action, "height": 300, "scale": scale}})
                elif i:
                    commands.append({"key": action})
                commands.extend([{"advanceMs": 1800}, {"tree": True},
                                 {"screenshot": (matrix.root / f"{key}-{i}.png").as_posix()}])
            matrix.add(key, theme, scale, commands, motion="reduce")
            jobs[key] = path, scale, commands, states
    if matrix.args.recheck:
        assert json.loads((matrix.root/"report.json").read_bytes())["reference"] == hashes
    matrix.report["reference"] = hashes
    results = matrix.run(source="examples/carousel/src/Widths.rv")
    for key, (path, scale, commands, states) in jobs.items():
        assert digest(path) == hashes[key] and reference(path) == states
        scores(matrix, path, scale, results[key], commands, states)
    matrix.finish()
    print("Profiles", len(jobs), "issues", len(matrix.report["issues"]))
    return int(bool(matrix.report["issues"]))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    raise SystemExit(run())
