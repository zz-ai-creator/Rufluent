"""Compare the Rust toolbar consumer with the stable React recordings."""
import hashlib
import json
from pathlib import Path
import ruvis_pin
import sys
import tempfile

from context_matrix import themed_source
from context_regions import frame_regions, add_context_margin
from visual_matrix import static_template_order
from PIL import Image, ImageChops

if not __debug__:
    raise RuntimeError("Assertions required")
cli, renderer, reference = map(Path, sys.argv[1:4])
choices = sys.argv[4:] == ["--choices"]
assert choices or len(sys.argv) == 4
prefix = "toolbar-choices-" if choices else "toolbars-"
out = Path(tempfile.mkdtemp(dir="target/rust", prefix=prefix)).resolve()
print(out, flush=True)
report = {"cli": hashlib.sha256(cli.read_bytes()).hexdigest(), "issues": [], "cases": {}}
scenario = json.loads((Path("examples/toolbars") / ("choices.json" if choices else "test.json")).read_bytes())


def edges(box):
    return box["x"], box["y"], box["x"] + box["width"], box["y"] + box["height"]


def prepare(theme, scale):
    key = f"{theme}-{scale}"
    states = json.loads((reference / f"{key}.json").read_bytes())
    if choices:
        assert len(states) == 18 and states[-1]["history"] == "History f:B,I;f:I;a:R;a:R;a:L;x:D;x:D;f:I,B;."
    else:
        assert len(states) == 24 and states[-1]["history"] == "History PUMC."
    boxes = states[0]["boxes"]
    checks = []
    steps = [{"tree": True}]
    for i, state in enumerate(states):
        assert state["boxes"] == boxes
        if i:
            action, focus, log = scenario[(i-1)*3:i*3]
            kind = state["action"]
            if kind in ("hover", "down", "up"):
                assert action == {{"hover":"pointerMove", "down":"pointerDown", "up":"pointerUp"}[kind]:[72,36]}
            else:
                assert action == {"key":kind}
            assert focus == {"assertFocused":state["focus"]} and log == {"assertVisible":state["history"]}
            steps.extend([action, focus, log])
        if choices:
            buttons = [b for b in boxes if b["role"] in ("button","radio")]
            assert len(state["values"]) == len(buttons) == 6
            for b,v in zip(buttons, state["values"]):
                assert v in ("true","false")
                checks.append((len(steps), b, v == "true", state["focus"]))
                steps.append({"inspect":{"label":b["name"], "role":b["role"].capitalize()}})
        steps.append({"screenshot": (out / f"{key}-{i}.png").as_posix()})
    path = out / f"{key}.json"
    path.write_text(json.dumps(steps, indent=2))
    return (key, scale, states, steps, checks), dict(
        id=key, theme="light", scale=scale, motion="reduce", scenario=str(path)
    )


def compare(key, scale, states, steps, checks, data):
    assert data["ok"] and data["behavior"] == "rust" and not data["requiresVm"]
    assert len(data["steps"]) == len(steps) and all(s["ok"] for s in data["steps"])
    assert data["steps"][0]["action"] == "tree"
    # Both fixtures are unrolled. Positioned separators may paint after
    # the last button even though they precede it in the source tree.
    elements = static_template_order(data["steps"][0]["elements"])
    first = next(i for i,n in enumerate(elements) if n["role"] == "Toolbar")
    last = max(i for i,n in enumerate(elements) if n["role"] == "Button")
    nodes = [n for n in elements[first:last+1] if n["type"] in ("div", "button")]
    boxes = states[0]["boxes"]
    assert len(nodes) == len(boxes) == (9 if choices else 19)
    metrics = report["cases"][key] = {"maxEdge": 0, "boxes": len(nodes), "regions": {}, "pixelCounts": {}}
    for n, b in zip(nodes, boxes):
        if b["role"] == "presentation":
            assert not n["role"]
        else:
            assert n["role"] == ("RadioGroup" if b["role"] == "radiogroup" else b["role"].capitalize()) and n["label"] == b["name"]
            if b["role"] in ("toolbar", "separator"):
                assert n["orientation"] == b["orientation"]
            else:
                assert n["disabled"] == b["disabled"]
        delta = max(abs(a-c) for a,c in zip(edges(n["layoutBounds"]), edges(b)))
        metrics["maxEdge"] = max(metrics["maxEdge"], delta)
        if delta > 1:
            report["issues"].append([key, b["name"], "geometry", delta])
    for j,box,checked,focus in checks:
        sem = data["steps"][j]["semantics"]
        assert sem["name"] == box["name"] and sem["role"] == box["role"].capitalize()
        assert sem["focused"] == (box["name"] == focus)
        field = "checked" if box["role"] == "radio" else "ariaPressed"
        assert sem[field] is checked, (key,j,sem)
    metrics["steps"] = len(steps)
    for i, state in enumerate(states):
        shot = f"{key}-{i}.png"
        assert state["hashes"] == [hashlib.sha256((reference / shot).read_bytes()).hexdigest()] * 5
        with Image.open(reference / shot) as a, Image.open(out / shot) as b:
            assert a.size == b.size == (480*scale,360*scale)
            r,g,b = ImageChops.difference(a.convert("RGB"), b.convert("RGB")).split()
        diff = ImageChops.lighter(ImageChops.lighter(r,g),b)
        regions = frame_regions(out, shot, diff)
        for index, box in enumerate(boxes):
            label = box["name"] or f'{index}-{box["role"]}'
            add_context_margin(regions, label, scale, edges(box))
            if box["role"] not in ("toolbar","button","radio"):
                continue
            x,y,right,bottom = edges(box)
            for pad in (0,3):
                regions[f'{box["name"]}+{pad}'] = diff.crop(tuple(round(v*scale) for v in
                    (x-pad,y-pad,right+pad,bottom+pad)))
        results = metrics["regions"][i] = {}
        counts = metrics["pixelCounts"][i] = {}
        for name,region in regions.items():
            hist = region.histogram()
            over = sum(hist[9:])
            counts[name] = dict(exact=sum(hist[1:]), total=region.width * region.height)
            results[name] = [over,region.getextrema()[1]]
            if over > .01*region.width*region.height:
                report["issues"].append([key,i,name,"pixels",over])
    (out / "report.json").write_text(json.dumps(report, indent=2))
    print(key, metrics["steps"], metrics["maxEdge"], len(report["issues"]), flush=True)


entry = Path("examples/toolbars/src") / ("Choices.rv" if choices else "App.rv")
for theme in ("light", "dark"):
    source = themed_source(entry, theme)
    report.setdefault("providers", {})[theme] = hashlib.sha256(Path(source).read_bytes()).hexdigest()
    cases, jobs = zip(*(prepare(theme, scale) for scale in (1, 2)))
    matrix = out / f"{theme}.json"
    matrix.write_text(json.dumps(jobs))
    proc = ruvis_pin.run_matrix(cli, renderer, "rufluent-toolbars", matrix, out / f"{theme}.trace.json", source)
    result = json.loads(proc.stdout)
    assert not proc.returncode, str(result.get("diagnostics", out))[:500]
    for case, row in zip(cases, result["cases"], strict=True):
        assert row["id"] == case[0] and row["exitCode"] == 0
        compare(*case, row["result"])
sys.exit(int(bool(report["issues"])))
