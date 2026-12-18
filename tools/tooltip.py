"""Compare tooltip timing, names, focus, placement and pixels with the locked browser trace."""
import json
from pathlib import Path
import sys

from PIL import Image, ImageChops
from evidence import digest
import preview

root = Path("target/tooltip")
entry = Path("examples/tooltip/App.ruvue")
ref = root / "react.json"


def center(rect):
    return [round(rect[axis] + rect[size] / 2) for axis, size in (("x", "width"), ("y", "height"))]


def inspect_buttons(buttons):
    return [{"inspect": {"label": b["name"], "role": "Button"}} for b in buttons]


def plan(web, key, engine):
    trace = web["cases"][key]
    buttons = trace[0]["buttons"]
    tips = [s["tips"][0] for s in trace[1:4]]
    steps = inspect_buttons(buttons)
    pictures = []
    for button, tip, state in zip(buttons[:3], tips, trace[1:4], strict=True):
        base = key + "-" + button["text"]
        source = root / (base + ".png")
        assert state["frames"] == [digest(source)] * 5
        dest = root / (base + "-" + engine + ".png")
        steps.extend([{"pointerMove": center(button)}, {"advanceMs": 300}])
        pictures.append((len(steps), tip, source, dest))
        steps.extend([{"inspect": {"label": tip["text"], "role": "Tooltip"}},
                      {"screenshot": dest.as_posix()}, {"key": "Escape"},
                      {"assertHidden": {"label": tip["text"], "role": "Tooltip"}}, {"pointerMove": [4, 4]}])
    steps.extend(inspect_buttons(buttons))
    timing = [(0, trace[0]), (len(steps) - len(buttons), trace[-1])]
    for i, state in enumerate(web["timing"]):
        action = state["action"]
        if isinstance(action, int):
            steps.append({"advanceMs": action})
        elif action.startswith("hover "):
            steps.append({"pointerMove": center(next(b for b in buttons if b["text"] == action[6:]))})
        elif action == "away":
            steps.append({"pointerMove": [4, 4]})
        elif action == "tip":
            steps.append({"pointerMove": center(tips[0])})
        else:
            steps.append({"key": action})
        # Check boundaries and settled states, with separate event-order assertions.
        if i in (1, 2, 5, 7, 8, 11, 12, 15, 16, 19, 21, 23, 26, 27, 30, 32):
            visible = [t["text"] for t in state["tips"]]
            for tip in tips:
                op = "assertVisible" if tip["text"] in visible else "assertHidden"
                steps.append({op: {"label": tip["text"], "role": "Tooltip"}})
            timing.append((len(steps), state))
            steps.extend(inspect_buttons(buttons))
    return steps, pictures, timing


def compare(web, key, engine, cli, renderer, issues):
    theme, scale = key.split("-")
    steps, pictures, timing = plan(web, key, engine)
    path = root / (key + "-" + engine + ".json")
    path.write_bytes(json.dumps(steps).encode())
    proc = preview.run([cli, "test", str(entry), "--backend", "ruvis", "--ruvis-path", renderer,
                        "--theme", theme, "--scale", scale, "--engine", engine,
                        "--scenario", str(path), "--json"], capture_output=True, encoding="utf8", timeout=180)
    path.with_suffix(".trace.json").write_bytes(proc.stdout.encode())
    data = json.loads(proc.stdout)
    if not data["ok"] or data["engine"] != engine:
        raise RuntimeError(data["diagnostics"])
    records = data["steps"]
    assert [r["action"] for r in records] == [next(iter(s)) for s in steps]
    assert all(r["ok"] for r in records)
    events = [e["args"] for e in data["events"] if e["name"] == "changed"]
    trace = web["cases"][key]
    if events != trace[-1]["events"] + web["timing"][-1]["events"]:
        issues.append([key, "events", events])
    errors = []
    for start, state in timing:
        for index, button in enumerate(state["buttons"]):
            record = records[start + index]
            sem = record["semantics"]
            actual = [sem["role"], sem["name"], sem["description"], sem["focused"], sem["accessibilityHidden"]]
            expected = ["Button", button["name"], button["description"], button["text"] == state["focus"], False]
            if actual != expected:
                issues.append([key, start, actual, expected])
            errors.extend(abs(record["layoutBounds"][k] - button[k]) for k in ("x","y","width","height"))
    frames = []
    for index, tip, source, dest in pictures:
        record = records[index]
        sem = record["semantics"]
        assert sem["role"] == "Tooltip" and not sem["focused"] and not sem["accessibilityHidden"]
        errors.extend(abs(record["layoutBounds"][k] - tip[k]) for k in ("x","y","width","height"))
        a, b = [Image.open(p).convert("RGB") for p in (source, dest)]
        assert a.size == b.size == (512 * int(scale), 240 * int(scale))
        diff = ImageChops.difference(a,b)
        pixels = sum(n for n,c in diff.getcolors(a.width*a.height) if c != (0,0,0))
        # Partition by the browser border box. Keep every pixel in the full-frame gate.
        x, y, w, h = (tip[k] for k in ("x", "y", "width", "height"))
        def region(left, top, right, bottom):
            return tuple(round(v * int(scale)) for v in (left, top, right, bottom))
        surface = region(x, y, x+w, y+h)
        content = region(x+12, y+5, x+w-12, y+h-7)
        def changed(rect):
            crop = diff.crop(rect)
            return sum(n for n,c in crop.getcolors(crop.width*crop.height) if c != (0,0,0))
        def colored(image):
            patch = image.crop(content)
            return sum(n for n,(r,g,b) in patch.getcolors(patch.width*patch.height) if r != g or g != b)
        point = (round((x+6)*int(scale)), round((y+h/2)*int(scale)))
        fill = [im.getpixel(point) for im in (a,b)]
        if fill[0] != fill[1]:
            issues.append([key, tip["text"], "fill", fill])
        frames.append(dict(native=digest(dest), reference=digest(source), pixels=pixels,
                           outside=pixels-changed(surface), text=changed(content),
                           nonGray=[colored(a), colored(b)], fill=fill))
        if pixels:
            issues.append([key, tip["text"], "pixels", pixels])
    if max(errors) > 1:
        issues.append([key, "geometry", max(errors)])
    return dict(steps=len(steps), events=events, frames=frames, maxError=max(errors))


if __name__ == "__main__":
    cli, renderer, engine = sys.argv[1:]
    web = json.loads(ref.read_bytes())
    assert web["version"] == "9.75.0" and set(web["cases"]) == {"light-1","light-2","dark-1","dark-2"}
    issues = []
    files = [entry, ref, Path(__file__).resolve().relative_to(Path.cwd()), Path("tools/reference/tooltip.cjs"),
             Path("tools/reference/tooltip.jsx"), Path("tools/reference/stable.cjs"),
             Path("tools/reference/package-lock.json"), Path("crates/rufluent/src/index.ts"),
             Path("crates/rufluent/components/RButton.ruvue"), Path("crates/rufluent/components/RTheme.ruvue"), Path("crates/rufluent/components/overlay/RTooltip.ruvue")]
    report = dict(engine=engine, cli=digest(Path(cli)), sources={p.as_posix():digest(p) for p in files}, issues=issues)
    report["cases"] = {key: compare(web, key, engine, cli, renderer, issues) for key in web["cases"]}
    (root / (engine + ".json")).write_bytes(json.dumps(report,indent=2).encode())
    print(engine, len(issues), issues[:4])
    sys.exit(int(bool(issues)))
