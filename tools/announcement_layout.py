"""Compare visible announcement scopes and message delivery with Fluent UI React."""
import argparse
import hashlib
import json
from pathlib import Path
import ruvis_pin
import sys
import tempfile

from PIL import Image, ImageChops
from context_matrix import themed_source

if not __debug__:
    raise RuntimeError("Enable assertions")

parser = argparse.ArgumentParser(description=__doc__)
for arg in ("cli", "renderer", "ref"):
    parser.add_argument(arg, type=Path)
parser.add_argument("--recheck", type=Path, help="Rescore an existing capture without running a host")
args = parser.parse_args()
cli, renderer, ref = args.cli, args.renderer, args.ref
Path("target/rust").mkdir(parents=True, exist_ok=True)
out = Path(tempfile.mkdtemp(prefix="announcement-layout-", dir="target/rust")).resolve()
print(out, flush=True)
capture = args.recheck.resolve() if args.recheck else out
stages = ["start", "collapse", "restore", "nested", "hide", "show", "again", "next",
          "end", "back", "previous", "first"]


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def edges(box):
    x, y = box["x"], box["y"]
    return x, y, x + box["width"], y + box["height"]


def pixels(image):
    hist = image.histogram()
    count = sum(hist[9:])
    return dict(over8=count, different=sum(hist[1:]), peak=image.getextrema()[1],
                fraction=count / (image.width * image.height))


def replay(key, theme, scale):
    data = read(ref / f"{key}.json")
    assert (data["version"], data["theme"], data["scale"]) == ("9.75.0", theme, scale)
    states = data["states"]
    assert [s["action"] for s in states] == stages
    assert [s["custom"]["text"] for s in states] == [""] * 3 + ["Private"] * 9
    steps, starts = [], []
    for state in states:
        file = key + "-" + state["action"] + ".png"
        assert state["file"] == file and state["frames"] == [digest(ref / file)] * 5
        steps.extend(state["events"])
        steps.append({"advanceMs": 300})
        starts.append(len(steps))
        steps.extend([{"tree": True}, {"announcement": True}, {"screenshot": (capture / file).as_posix()}])
        if state["custom"]["text"]:
            steps.append({"inspect": "Private"})
    scenario = capture / f"{key}.json"
    if args.recheck:
        assert read(scenario) == steps, f"Changed actions in {key}"
    else:
        scenario.write_text(json.dumps(steps), encoding="utf-8")
    jobs.append(dict(id=key, theme=theme, scale=scale, motion="reduce", scenario=str(scenario)))
    return data, starts, len(steps)


def compare(key, result):
    data, starts, count = plans[key]
    scale = data["scale"]
    steps = result["steps"]
    assert result["ok"] and result["behavior"] == "rust" and not result["requiresVm"]
    assert len(steps) == count and all(s["ok"] for s in steps)
    case = report["cases"][key] = dict(steps=count, browser=data["browser"], frames={})
    first_id = None
    for state, index in zip(data["states"], starts, strict=True):
        name = state["action"]
        nodes = steps[index]["elements"]
        boxes = {}
        frame = case["frames"][name] = dict(boxes=boxes)
        screen = state["file"]
        with Image.open(ref / screen) as web, Image.open(capture / screen) as native:
            assert web.size == native.size == (420 * scale, 240 * scale)
            delta = ImageChops.difference(web.convert("RGB"), native.convert("RGB"))
        delta.save(out / f"{key}-{name}.diff.png")
        red, green, blue = delta.split()
        diff = ImageChops.lighter(ImageChops.lighter(red, green), blue)

        def check(label, actual, wanted):
            if actual != wanted:
                report["issues"].append([key, name, label, actual, wanted])

        def measure(label, web_box, native_box, button=False):
            edge = max(abs(a - b) for a, b in zip(edges(web_box), edges(native_box)))
            box = boxes[label] = dict(edge=edge, web=edges(web_box), native=edges(native_box))
            if edge > 1:
                report["issues"].append([key, name, label, "edge", edge])
            left, top, right, bottom = [round(n * scale) for n in edges(web_box)]
            margin = 4 * scale
            area = diff.crop((max(0, left - margin), max(0, top - margin),
                              min(diff.width, right + margin), min(diff.height, bottom + margin)))
            box.update(pixels(area))
            if box["fraction"] > 0.01:
                report["issues"].append([key, name, label, "fraction", box["fraction"]])
            if button:
                cx, cy = (left + right) // 2, (top + bottom) // 2
                samples = [(left, cy), (right - 1, cy), (cx, top), (cx, bottom - 1), (cx, top + 5 * scale)]
                peak = box["flatPeak"] = max(diff.getpixel(p) for p in samples)
                if peak > 1:
                    report["issues"].append([key, name, label, "flat", peak])

        full = frame["viewport"] = pixels(diff)
        if full["fraction"] > 0.01:
            report["issues"].append([key, name, "viewport", full["fraction"]])
        buttons = [n for n in nodes if n["role"] == "Button"]
        # The native draw list paints a raised focus ring last. Compare the single
        # column in visual order. Forward and reverse Tab check actual navigation.
        frame["paintOrder"] = [n["label"] for n in buttons]
        buttons.sort(key=lambda n: n["layoutBounds"]["y"])
        expected = [(n["name"], bool(n["attrs"].get("focused")), False, False) for n in state["ax"]]
        check("buttons", [(n["label"], n["focused"], n["disabled"], n["accessibilityHidden"])
                          for n in buttons], expected)
        for row, element in zip(state["buttons"], buttons):
            measure(row["text"], row, element["layoutBounds"], True)

        assert nodes[1]["type"] == "div"
        measure("provider", state["provider"], nodes[1]["layoutBounds"])
        sinks = [n for n in nodes if (n["elementId"] or "").startswith("announce-")]
        check("sink", [(n["layoutBounds"]["width"], n["layoutBounds"]["height"],
                        n["accessibilityHidden"]) for n in sinks], [(1, 1, True)] if len(expected) == 4 else [])
        check("root announcement", steps[index + 1]["announcement"], None)
        messages = [n for n in nodes if n["elementId"] == "custom"]
        # Empty zero-area nodes can be absent from the paint tree. The provider must
        # still end at the browser edge, and the same target must receive Nested.
        row = state["custom"]
        if row["text"] or messages:
            check("message", [n["text"] for n in messages], [row["text"]])
        if messages:
            message, = messages
            if first_id is None:
                first_id = message["id"]
            check("target id", message["id"], first_id)
            measure("custom", row, message["layoutBounds"])
        if row["text"]:
            for prop in ("fontSize", "fontWeight", "lineHeight"):
                check(prop, steps[index + 3]["style"].get(prop), row[prop])


jobs, plans = [], {}
for theme in ("light", "dark"):
    for scale in (1, 2):
        key = f"{theme}-{scale}"
        plans[key] = replay(key, theme, scale)
if args.recheck:
    original = read(capture / "report.json")
    assert original["cli"] == digest(cli) and original["reference"] == ref.name

# Older receipts used system themes. New captures reproduce the React page's
# light document with a named theme on the provider.
legacy = args.recheck and (capture / "matrix.json").exists()
paths, cases = [], []
for mode in ([""] if legacy else ["light", "dark"]):
    prefix = mode + "-" if mode else ""
    matrix = capture / (prefix + "matrix.json")
    trace = capture / (prefix + "trace.json")
    batch = jobs if legacy else [dict(j, theme="light") for j in jobs if j["theme"] == mode]
    if args.recheck:
        assert read(matrix) == batch
    else:
        source = themed_source(Path("examples/providers/src/Announce.rv"), mode,
                               ["Sender.rv"], root=b'<RFluentProvider class="stack">')
        matrix.write_text(json.dumps(batch, indent=2), encoding="utf-8")
        proc = ruvis_pin.run_matrix(cli, renderer, "rufluent-providers", matrix, trace, source)
        (out / (prefix + "stderr.log")).write_bytes(proc.stderr)
        proc.check_returncode()
    data = read(trace)
    assert data["ok"]
    cases.extend(data["cases"])
    paths.extend([trace, matrix])
    pin = trace.with_suffix(".pin.json")
    if not legacy or pin.exists():
        ruvis_pin.check_record(pin, trace)
        paths.append(pin)
assert [c["id"] for c in cases] == list(plans)
report = dict(cli=digest(cli), reference=ref.name, cases={}, issues=[])
for case in cases:
    assert not case["exitCode"]
    compare(case["id"], case["result"])
# Old captures have only a report. New ones also bind the raw inputs.
receipt = capture / "inputs.json"
if not args.recheck or receipt.exists():
    for key in plans:
        paths.extend([capture / f"{key}.json", ref / f"{key}.json"])
        paths.extend(capture / f"{key}-{stage}.png" for stage in stages)
    inputs = dict(renderer=ruvis_pin.renderer_id(renderer), cli=digest(cli),
                  files={str(path.resolve()): digest(path) for path in paths})
    if args.recheck:
        assert read(receipt) == inputs, "Capture inputs changed"
    else:
        receipt.write_text(json.dumps(inputs, indent=2), encoding="utf-8")
if args.recheck:
    assert json.loads(json.dumps(report)) == original, "Capture no longer reproduces the recorded report"
(out / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
print("layout states", len(plans) * len(stages), "issues", len(report["issues"]))
sys.exit(int(bool(report["issues"])))
