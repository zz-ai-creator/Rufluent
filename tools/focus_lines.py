"""Compare editor borders, including both ends of the focus indicator after each Tab."""
import json

from PIL import Image, ImageChops

from gallery_pixels import regions
from option_themes import measure
from visual_matrix import VisualMatrix, digest


FIELDS = ("Name", "Files", "Count", "Format", "Color", "Notes")
ORDER = (*FIELDS[:5], "Open Color", "Notes")


def frame_name(state):
    if "phase" in state:
        return state.get("target", state["active"]) + "-" + state["phase"]
    return state["active"] + (f"-{state['time']}" if "time" in state else "")


def reference(source, theme, scale, motion=False):
    data = json.loads(source.read_bytes())
    assert (data["version"], data["theme"], data["scale"]) == ("9.75.0", theme, scale)
    assert data["viewport"] == {"width": 368, "height": 408}
    sequence = []
    for name in ORDER:
        times = (200,) if name == "Open Color" else (0, 25, 50, 100, 150, 200)
        sequence.extend((name, ms) for ms in (times if motion else (None,)))
    previous = None
    for (active, ms), state in zip(sequence, data["states"], strict=True):
        assert state["active"] == active
        assert state.get("time") == ms
        assert tuple(f["label"] for f in state["fields"]) == FIELDS
        assert [f["label"] for f in state["fields"] if f["focused"]] == [active.removeprefix("Open ")]
        if motion:
            for row in state["fields"]:
                assert row["timing"] == ["0.2s" if row["focused"] else "0.05s", "0s", "ease"]
                fraction = row["scaleX"]
                if (row["focused"] and 0 < ms < 200) or (row["label"] == previous and ms == 25):
                    assert 0 < fraction < 1
                else:
                    assert fraction == int((row["focused"] and ms == 200) or
                                           (row["label"] == previous and ms == 0))
            if ms == 200:
                previous = active.removeprefix("Open ")
        image = source.with_name(f"{source.stem}-{frame_name(state)}.png")
        assert state["hashes"] == [digest(image)] * 5
    return data["states"]


def compare(matrix, key, source, states, scale, actions, result):
    assert result["behavior"] == "rust" and not result["requiresVm"]
    assert all(step["ok"] and list(action) == [step["action"]]
               for action, step in zip(actions, result["steps"], strict=True))
    trees = [s["elements"] for s in result["steps"] if s["action"] == "tree"]
    frames = []
    matrix.report["cases"][key] = dict(steps=len(actions), frames=frames)
    for i, (state, tree) in enumerate(zip(states, trees, strict=True)):
        active = state["active"]
        frame = frame_name(state)
        image = source.with_name(f"{key}-{frame}.png")
        zones = matrix.regions(image, scale, source, f"/states/{i}")
        zones.append(dict(name="window", box=[0, 0, 368, 408], probes=[[4, 4]]))
        issues, errors = [], {}
        focus = [n["label"] for n in tree if n["focused"]]
        if focus != ([] if active is None else [active]):
            issues.append(["focus", focus, active])
        for row in state["fields"]:
            name = row["label"]
            host, = [n for n in tree if n["elementId"] == "field-" + name]
            error = measure(row["box"], host["layoutBounds"])
            errors[name] = error
            if error > 1:
                issues.append([name, "geometry", error])
            x, y, w, h = row["box"]
            top = [[x+w/2, y]] if "phase" in state else []
            zones.append(dict(name=name, box=row["box"], probes=top))
            samples = [[x+w/2, y+h-1]] if row["focused"] else []
            if "time" in state or "phase" in state:
                samples = [[x+w/2, y+h-1], [x+w/2, y+h-2]]
            zones.append(dict(name=name+" border", box=[x, y+h-2, w, 2], probes=samples))
        with Image.open(image) as web, Image.open(matrix.root / image.name) as native:
            assert web.size == native.size == (368 * scale, 408 * scale)
            r, g, b = ImageChops.difference(web.convert("RGB"), native.convert("RGB")).split()
        metrics = regions(dict(scale=scale, regions=zones), ImageChops.lighter(r, ImageChops.lighter(g, b)))
        issues.extend([m["name"], "pixels", m["over8"], m["flatPeak"]] for m in metrics if m["flagged"])
        matrix.report["issues"].extend([key, frame, *issue] for issue in issues)
        frames.append(dict(name=frame, focus=focus, bounds=errors, regions=metrics))


def run(*, motion=False):
    matrix = VisualMatrix("fields", prefix="focus-motion" if motion else "focus-lines")
    jobs = {}
    for theme in ("light", "dark"):
        for scale in (1, 2):
            key = f"{theme}-{scale}"
            source = matrix.args.reference / f"{key}.json"
            states = reference(source, theme, scale, motion)
            actions = []
            current, elapsed = None, 0
            for state in states:
                image = matrix.root / f"{key}-{frame_name(state)}.png"
                if state["active"] != current:
                    current = state["active"]
                    elapsed = 0
                    actions.append({"key": "Tab"})
                ms = state.get("time", 600)
                if ms > elapsed:
                    actions.append({"advanceMs": ms - elapsed})
                actions.extend([{"tree": True}, {"screenshot": image.as_posix()}])
                elapsed = ms
            matrix.add(key, theme, scale, actions, motion="no-preference" if motion else "reduce")
            jobs[key] = source, states, scale, actions
    results = matrix.run(source="examples/fields/src/FocusLines.rv")
    for key, job in jobs.items():
        compare(matrix, key, *job, results[key])
    matrix.finish()
    print("Cases", len(jobs), "issues", len(matrix.report["issues"]))
    return int(bool(matrix.report["issues"]))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    raise SystemExit(run())
