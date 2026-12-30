"""Compare two positioned history labels in both paint orders, using one host per editor."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

from PIL import Image, ImageChops
from visual_matrix import VisualMatrix, digest


GAPS = (20, 35, 55, 100)


def fixture(suite, matrix):
    # Derive the probe from the real editor example, keeping its data and handlers.
    package = Path("examples") / suite
    text = (package / "src/App.rv").read_text(encoding="utf-8")
    top, height = (618, 660) if suite == "textareas" else (532, 560)
    labels = []
    styles = [f".near {{ left: 16px; top: {top+15}px; }}"]
    for i, gap in enumerate(GAPS * 2):
        if i < len(GAPS):
            styles.append(f".gap{gap} {{ top: {top+gap}px; }}")
        names = ["near", f"gap{gap}"]
        if i >= len(GAPS):
            names.reverse()
        for name in names:
            labels.append(f'<text v-if="step === {i}" class="history {name}">{{{{ history }}}}</text>')
    changes = [
        (f'height="{height}px"', 'height="760px"'),
        ('<div class="stack">', '<div class="stack" @keydown="advance">'),
        ("    history: String,", "    history: String,\n    step: i32,"),
        ("impl State {", """impl State {
    fn advance(&mut self, event: KeyboardEvent) {
        if event.keyboard().key == "ArrowDown" {
            event.prevent_default();
            self.step += 1;
        }
    }"""),
        ('<text class="history">{{ history }}</text>', "\n      ".join(labels)),
        ("left: 16px; bottom: 0;", "left: 280px;"),
        (".stack {", "\n".join(styles) + "\n.stack {"),
    ]
    for old, new in changes:
        if text.count(old) != 1:
            raise ValueError(f"Review changed {suite} fixture near {old!r}")
        text = text.replace(old, new)
    body = text.encode()
    key = hashlib.sha256(body).hexdigest()
    path = package / "target" / "caret-order" / key / "CaretOrder.rv"
    if not matrix.args.recheck and not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as file:
            file.write(body)
    if path.read_bytes() != body:
        raise ValueError("Generated source changed")
    return path


def prepare(suite, web, key, matrix):
    multiline = suite == "textareas"
    expected = ["Normal4", "Normal7", "Normal9"] if multiline else ["Normal5", "Normal9", "Normal11"]
    assert web["version"] == "9.75.0"
    assert [click["label"] for click in web["clicks"]] == expected
    steps = [{"key": "Tab"}, {"type": "A"}, {"assertSelection": {"label": "Normal1", "display": "A", "caret": 1}}]
    if multiline:
        steps.extend([{"key": "Enter"}, {"assertSelection": {"label": "Normal1", "display": "A\n", "caret": 2}}])
    steps.extend([{"type": "B"}, {"assertFocused": "Normal1"}, {"key": "Tab"}, {"type": "x"},
                  {"assertFocused": "Locked1"}, {"key": "Tab"}, {"assertFocused": "Invalid1"}])
    for click in web["clicks"]:
        steps.extend({event: click["point"]} for event in ("pointerMove", "pointerDown", "pointerUp"))
        steps.extend([{"type": "F"}, {"assertFocused": click["label"]}])
    for i, (state, gap) in enumerate(zip(web["states"], GAPS * 2, strict=True)):
        reverse = i >= len(GAPS)
        assert state["tag"] == "multi" + ("reverse" if reverse else "plain") + str(gap)
        assert state["focus"] == expected[-1] and state["selection"] == [1, 1]
        top = 618 if multiline else 532
        coords = [[16, top+15], [280, top+gap]]
        if reverse:
            coords.reverse()
        labels = state["labels"]
        assert [item["bounds"][:2] for item in labels] == coords
        assert labels[0]["text"] and labels[0]["text"] == labels[1]["text"]
        name = f"{suite}-{key}-{i}.png"
        assert state["hashes"] == [digest(matrix.args.reference / name)] * 5
        if i:
            steps.append({"key": "ArrowDown"})
        steps.extend([{"assertFocused": state["focus"]}, {"assertVisible": labels[0]["text"]},
                      {"screenshot": (matrix.root / name).as_posix()}])
    return steps


def chromatic(image):
    r, g, b = image.split()
    mask = ImageChops.lighter(ImageChops.difference(r, g), ImageChops.difference(g, b))
    return sum(mask.histogram()[1:])


def outline_regions(suite):
    # Chrome verifies this geometry for every frame before the screenshot.
    layout = Path(__file__).with_name("reference") / "caret_outline.json"
    spec = json.loads(layout.read_bytes())
    size = spec["radius"]
    for index, (top, height) in enumerate(spec[suite], 1):
        for mode, left in spec["columns"].items():
            for v, y in (("T", top), ("B", top + height - size)):
                for h, x in (("L", left), ("R", left + spec["width"] - size)):
                    yield dict(name=f"{mode}{index}-{v}{h}", box=[x, y, size, size])


def compare(matrix, suite, key, scale, meta, states):
    corners = list(outline_regions(suite))
    rows = matrix.report["cases"][key] = []
    for i, state in enumerate(states):
        name = f"{suite}-{key}-{i}.png"
        zones = matrix.regions(matrix.args.reference / name, scale, meta, f"/states/{i}/hashes")
        a, b = [Image.open(folder / name).convert("RGB") for folder in (matrix.args.reference, matrix.root)]
        assert a.size == b.size == (720*scale, 760*scale)
        for item in state["labels"]:
            x, y, w, h = item["bounds"]
            zones.append(dict(name=state["tag"] + str(x), box=item["bounds"]))
            rect = tuple(round(v*scale) for v in (x, y, x+w, y+h))
            assert 0 <= rect[0] < rect[2] <= a.width and 0 <= rect[1] < rect[3] <= a.height
            web, native = a.crop(rect), b.crop(rect)
            r, g, blue = ImageChops.difference(web, native).split()
            diff = ImageChops.lighter(r, ImageChops.lighter(g, blue))
            over = sum(diff.histogram()[9:])
            row = [state["tag"], x, chromatic(web), chromatic(native), over]
            rows.append(row)
            if over*100 > diff.width*diff.height or bool(row[2]) != bool(row[3]):
                matrix.report["issues"].append([key, *row])
        zones.extend(corners)


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions")
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("suite", choices=["inputs", "textareas"])
    args, argv = parser.parse_known_args()
    suite = args.suite
    matrix = VisualMatrix(suite, argv, prefix="order-" + suite)
    refs = matrix.report["references"] = {}
    cases = {}
    for theme in ("light", "dark"):
        for scale in (1, 2):
            key = f"{theme}-{scale}"
            meta = matrix.args.reference / f"{suite}-{key}.json"
            refs[key] = digest(meta)
            web = json.loads(meta.read_bytes())
            cases[key] = (scale, meta, web["states"])
            matrix.add(key, theme, scale, prepare(suite, web, key, matrix))
    if matrix.args.recheck:
        if refs != json.loads((matrix.root / "report.json").read_bytes())["references"]:
            raise ValueError("Browser records changed")
    for key, result in matrix.run(source=fixture(suite, matrix)).items():
        assert result["behavior"] == "rust" and not result["requiresVm"]
        assert all(step["ok"] for step in result["steps"])
        compare(matrix, suite, key, *cases[key])
    matrix.finish()
    print(suite, len(matrix.report["issues"]), "issues")
    return int(bool(matrix.report["issues"]))


if __name__ == "__main__":
    sys.exit(main())
