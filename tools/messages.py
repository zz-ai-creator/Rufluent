"""Replay the stable Fluent MessageBar recordings and retain strict differences."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from PIL import Image, ImageChops

if not __debug__:
    raise RuntimeError("Assertions required")
cli, renderer, reference = map(Path, sys.argv[1:4])
rtl = "--rtl" in sys.argv[4:]
update = "--update" in sys.argv[4:]
resize = "--resize" in sys.argv[4:]
if sys.argv[4:] not in ([], ["--resize"], ["--update"], ["--rtl"]):
    raise SystemExit("Choose one of --resize, --update or --rtl")
out = Path(tempfile.mkdtemp(dir="target/rust", prefix="messages-")).resolve()
print(out, flush=True)
entry = Path("examples/messages/src/Update.rv" if update else "examples/messages/src/App.rv")
if rtl:
    rtl_dir = entry.parents[1] / "target" / out.name
    rtl_dir.mkdir(parents=True, exist_ok=True)
    source = entry.read_text(encoding="utf-8")
    assert source.count('class="page"') == 1
    entry = rtl_dir / "Rtl.rv"
    entry.write_bytes(source.replace('class="page"', 'class="page" dir="rtl"').encode())
report = {"cli": hashlib.sha256(cli.read_bytes()).hexdigest(), "cases": {}, "issues": []}


def edges(r):
    return r["x"], r["y"], r["x"] + r["width"], r["y"] + r["height"]


def compare(theme, scale):
    key = f"{theme}-{scale}"
    web = json.loads((reference / (key + ".json")).read_bytes())
    assert web["version"] == "9.75.0"
    states = web["states"]
    expected = [None,"Tab","Enter","Space"] if update else [640,260,245,310,640] if resize else [None, "Tab", "Enter", "Tab", "Tab", "Space", "Shift+Tab", "Enter"]
    assert [s["action"] for s in states] == expected
    metrics = report["cases"][key] = {"steps": 0, "boxes": 0, "maxEdge": 0, "regions": {}}
    actions, checks = [], []
    for i, state in enumerate(states):
        shot = state["shot"]
        assert state["frames"] == [hashlib.sha256((reference / shot).read_bytes()).hexdigest()] * 5
        if resize:
            actions.append({"setViewport":{"width":state["action"],"height":480,"scale":scale}})
        elif state["action"]:
            actions.append({"key": state["action"]})
        actions.extend([{"advanceMs": 300}, {"assertFocused": state["focus"]}])
        if not update:
            actions.append({"assertHidden" if i in (5, 6) else "assertVisible": "Dismiss"})
        groups = [row for row in state["boxes"] if row["role"] == "group"]
        expected_names = (["Uploaded" if i == 2 else "Unavailable"] if update else
                          ["Sync","Connected","Storage"] + ([] if i in (5,6) else ["Offline"]) + [None])
        assert [r.get("label") for r in groups] == expected_names
        for row in state["boxes"]:
            role = "Button" if row["part"] == "button" else "Group" if row.get("label") else None
            if role:
                label = row.get("label") or row["text"]
                checks.append((len(actions), i, role, label, row))
                actions.append({"inspect": {"label": label, "role": role}})
        actions.append({"screenshot": (out / shot).as_posix()})
    scenario = out / f"{key}.json"
    scenario.write_text(json.dumps(actions, indent=2))
    proc = subprocess.run([cli, "test", "-p", "rufluent-messages",
                           entry, "--engine", "native",
                           "--ruvis-path", renderer, "--theme", theme, "--scale", str(scale),
                           "--motion", "reduce", "--scenario", scenario, "--json"], capture_output=True)
    (out / f"{key}.trace.json").write_bytes(proc.stdout)
    data = json.loads(proc.stdout)
    assert data["ok"] and not proc.returncode, data["diagnostics"]
    assert not data["requiresVm"] and data["behavior"] == "rust"
    assert len(data["steps"]) == len(actions) and all(s["ok"] for s in data["steps"])
    metrics["steps"] = len(actions)
    titles = {}
    for idx, i, role, label, row in checks:
        step = data["steps"][idx]
        sem = step["semantics"]
        assert (sem["role"], sem["name"], sem["accessibilityHidden"]) == (role, label, False)
        if role == "Group":
            title = sem["labelledBy"]
            assert title and title not in titles.setdefault(i, set())
            titles[i].add(title)
        if role == "Button":
            assert sem["disabled"] == (label == "Manage")
        delta = max(abs(a-b) for a, b in zip(edges(row), edges(step["layoutBounds"])))
        metrics["boxes"] += 1
        metrics["maxEdge"] = max(metrics["maxEdge"], delta)
        if delta > 1:
            report["issues"].append([key, i, label, "geometry", delta])
    if update:
        assert all(ids == titles[0] for ids in titles.values())
    for i, state in enumerate(states):
        shot = state["shot"]
        with Image.open(reference / shot) as a, Image.open(out / shot) as b:
            w,h = (state["action"],480) if resize else (640,360)
            assert a.size == b.size == (w*scale, h*scale)
            red, green, blue = ImageChops.difference(a.convert("RGB"), b.convert("RGB")).split()
        diff = ImageChops.lighter(ImageChops.lighter(red, green), blue)
        results = metrics["regions"][i] = {}
        boxes = [{"part":"viewport","x":0,"y":0,"width":w,"height":h}, *state["boxes"]]
        for j,row in enumerate(boxes):
            name = f'{j}-{row["part"]}'
            x,y,r,bottom = edges(row)
            if row["part"] == "fui-MessageBar":
                for u,v in [(x+6,y+5),(x+6,y+.5)]:
                    error = diff.getpixel((int(u*scale),int(v*scale)))
                    if error > 1:
                        report["issues"].append([key,i,name,"flat",error])
            for pad in ([0,4] if row["part"] == "button" else [0]):
                crop = diff.crop(tuple(round(v*scale) for v in (x-pad,y-pad,r+pad,bottom+pad)))
                over = sum(crop.histogram()[9:])
                assert crop.width and crop.height
                label = f"{name}+{pad}"
                results[label] = [over, crop.getextrema()[1]]
                if over > crop.width*crop.height*.01:
                    report["issues"].append([key,i,label,"pixels",over])
    if resize or update:
        first = states[0 if resize else 1]["shot"]
        last = states[-1]["shot"]
        for folder in (reference, out):
            with Image.open(folder / first) as a, Image.open(folder / last) as b:
                assert a.size == b.size and a.convert("RGB").tobytes() == b.convert("RGB").tobytes()
        metrics["restored"] = True
    (out / "report.json").write_text(json.dumps(report, indent=2))
    print(key, metrics["steps"], metrics["maxEdge"], len(report["issues"]), flush=True)


for theme in ("light", "dark"):
    for scale in (1, 2):
        compare(theme, scale)
sys.exit(int(bool(report["issues"])))
