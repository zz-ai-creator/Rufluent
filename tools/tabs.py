"""Replay the same navigation and activation sequence against the public Rust package."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from PIL import Image, ImageChops

if not __debug__:
    raise RuntimeError("Assertions required")
cli, renderer, reference = map(Path, sys.argv[1:])
target = ["-p", "rufluent-tabs"]
root = Path(tempfile.mkdtemp(dir="target/rust", prefix="tabs-")).resolve()
print(root, flush=True)
report = {"cli": hashlib.sha256(cli.read_bytes()).hexdigest(), "cases": {}, "issues": []}


def edges(b):
    return b["x"], b["y"], b["x"] + b["width"], b["y"] + b["height"]


def compare(theme, scale):
    key = f"{theme}-{scale}"
    meta = json.loads((reference / (key + ".json")).read_bytes())
    states = meta["states"]
    assert meta["version"] == "9.75.0" and len(states) == 16
    if meta.get("pointer"):
        assert states[-1]["history"] == "History FTTWD."
    elif meta.get("reentry"):
        assert [next((b["name"] for b in state["boxes"] if b["focused"]), None) for state in states] == [
            None, "Home", "Files", "News", "Home", "Files", "Files", "Files", "Home", "News",
            "Files", "News", "Daily", "Weekly", "News", "Daily"]
    else:
        assert states[-1]["history"] == "History FHNTPWTTTNN."
    entrypoint = ["examples/tabs/src/Icons.rv"] if meta.get("icons") else target
    if meta.get("skins"):
        assert meta["skins"] == ["subtle-circular", "filled-circular", "subtle"] and meta["icons"]
        entrypoint = ["examples/tabs/src/Appearances.rv"]
    options = [*entrypoint, "--engine", "native", "--ruvis-path", renderer,
               "--theme", theme, "--scale", str(scale), "--motion", "reduce", "--json"]

    def run(cmd, *args):
        p = subprocess.run([cli, cmd, *options, *args], capture_output=True)
        (root / f"{key}.{cmd}.json").write_bytes(p.stdout)
        result = json.loads(p.stdout)
        assert not p.returncode and result["ok"], str(result["diagnostics"])[:420]
        assert not result["requiresVm"] and result["behavior"] == "rust"
        return result

    elements = run("tree")["elements"]
    assert [e["label"] for e in elements if e["role"] == "TabList"] == [
        name for role, name in states[0]["ax"] if role == "tablist"]
    if meta.get("icons"):
        glyphs = [e for e in elements if e["type"] == "div" and e["accessibilityHidden"]]
        assert len(glyphs) == 9 and all(not e["role"] and not e["focused"] for e in glyphs)
    actions, indexes = [], []
    for index, state in enumerate(states):
        action = state["action"]
        if meta.get("pointer") and action != "rest":
            x, y, w, h = state["boxes"][int(action[-1])]["bounds"]
            kind = {"hover": "pointerMove", "down": "pointerDown", "up": "pointerUp"}[action[:-1]]
            actions.append({kind: [int(x+w/2), int(y+h/2)]})
        elif action.startswith("click"):
            x, y, w, h = state["boxes"][int(action[5:])]["bounds"]
            actions.append({"clickAt": [int(x+w/2), int(y+h/2)]})
        elif action != "rest":
            actions.append({"key": action})
        actions.append({"assertVisible": state["history"]})
        indexes.append(len(actions))
        assert [b["name"] for b in state["boxes"]] == [n for r, n in state["ax"] if r == "tab"]
        actions.extend({"inspect": b["name"]} for b in state["boxes"])
        actions.append({"screenshot": (root / f"{key}-{index}.png").as_posix()})
    scenario = root / f"{key}.json"
    scenario.write_text(json.dumps(actions))
    steps = run("test", "--scenario", scenario)["steps"]
    assert len(steps) == len(actions) and all(step["ok"] for step in steps)
    for index, entry in enumerate(states):
        sample = f"{key}-{index}"
        start = indexes[index]
        observed = iter(steps[start:start+9])
        source = reference / (sample + ".png")
        assert entry["hashes"] == [hashlib.sha256(source.read_bytes()).hexdigest()] * 5
        web, native = [Image.open(p).convert("RGB") for p in (source, root / source.name)]
        assert web.size == native.size == (400 * scale, 320 * scale)
        r, g, b = ImageChops.difference(web, native).split()
        diff = ImageChops.lighter(ImageChops.lighter(r, g), b)
        rows = report["cases"][sample] = []
        for i, (row, step) in enumerate(zip(entry["boxes"], observed, strict=True)):
            x, y, w, h = row["bounds"]
            bounds = x, y, x+w, y+h
            error = max(abs(a-b) for a, b in zip(edges(step["layoutBounds"]), bounds))
            sem = step["semantics"]
            assert sem["role"] == "Tab" and sem["name"] == row["name"]
            for field in ("selected", "focused", "disabled"):
                expected = row[field]
                if field == "selected" and expected is not None:
                    expected = expected == "true"
                if sem[field] != expected:
                    report["issues"].append([sample, i, field, sem[field], expected])
            if error > 1:
                report["issues"].append([sample, i, "layout", error])
            crop = diff.crop(tuple(round(n * scale) for n in bounds))
            over = sum(crop.histogram()[9:])
            rows.append({"maxEdge": error, "over": over, "peak": crop.getextrema()[1]})
            if meta.get("icons"):
                gx, gy, gw, gh = row["glyph"]["bounds"]
                assert gw == gh == (24 if i >= 6 else 20)
                rect = gx, gy, gx+gw, gy+gh
                if index == 0:
                    delta = max(abs(a-b) for a, b in zip(edges(glyphs[i]["layoutBounds"]), rect))
                    rows[-1]["iconEdge"] = delta
                    if delta > 1:
                        report["issues"].append([sample, i, "iconLayout", delta])
                icon = diff.crop(tuple(round(n * scale) for n in rect))
                icon_over = sum(icon.histogram()[9:])
                point = round((gx+gw/2)*scale), round((gy+gh/2)*scale)
                center = diff.getpixel(point)
                assert "rgb" + str(web.getpixel(point)) == row["glyph"]["color"]
                rows[-1].update(iconOver=icon_over, iconCenter=center)
                if center > 1 or icon_over > icon.width * icon.height * .01:
                    report["issues"].append([sample, i, "icon", icon_over, center])
            if meta.get("skins"):
                # Inset from the left edge, between the border and the icon.
                background = diff.getpixel((round((x+4)*scale), round((y+h/2)*scale)))
                rows[-1]["backgroundDelta"] = background
                if background > 1:
                    report["issues"].append([sample, i, "background", background])
            if meta.get("pointer") and index and i == int(entry["action"][-1]):
                # Sample the horizontal or vertical indicator away from its end caps.
                if i >= 6:
                    point = round(x * scale) + scale, round((y + h / 2) * scale)
                else:
                    point = round((x + w / 2) * scale), round((y + h) * scale) - scale
                delta = diff.getpixel(point)
                rows[-1]["indicatorDelta"] = delta
                if delta > 1:
                    report["issues"].append([sample, i, "indicator", delta])
            if row["focused"]:
                # The Fluent focus shadow extends outside the border box.
                focus = diff.crop(tuple(round(n * scale) for n in (x-4, y-4, x+w+4, y+h+4)))
                focus_over = sum(focus.histogram()[9:])
                rows[-1]["focusOver"] = focus_over
                if focus_over > focus.width * focus.height * .01:
                    report["issues"].append([sample, i, "focus", focus_over])
            if over > crop.width * crop.height * .01:
                report["issues"].append([sample, i, "pixels", over])
    (root / "report.json").write_text(json.dumps(report, indent=2))
    print(key, len(actions), len(report["issues"]), flush=True)


def check_model():
    scenario = Path("examples/tabs/models.json")
    p = subprocess.run([cli, "test", "examples/tabs/src/Models.rv", "--engine", "native",
                        "--ruvis-path", renderer, "--scenario", scenario, "--json"], capture_output=True)
    (root / "models.json").write_bytes(p.stdout)
    result = json.loads(p.stdout)
    assert not p.returncode and result["ok"], str(result["diagnostics"])[:420]
    assert not result["requiresVm"] and result["behavior"] == "rust"
    assert len(result["steps"]) == len(json.loads(scenario.read_bytes())) == 18
    assert all(step["ok"] for step in result["steps"])
    report["modelSteps"] = len(result["steps"])


check_model()
for theme in ("light", "dark"):
    for scale in (1, 2):
        compare(theme, scale)
print(report["issues"][:4])
sys.exit(int(bool(report["issues"])))
