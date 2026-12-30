"""Compare editor borders, including both ends of the focus indicator after each Tab."""
import json

from PIL import Image, ImageChops

from gallery_pixels import regions
from option_themes import measure
from visual_matrix import VisualMatrix, digest


FIELDS = ("Name", "Files", "Count", "Format", "Color", "Notes")
ORDER = (*FIELDS[:5], "Open Color", "Notes")


def reference(source, theme, scale):
    data = json.loads(source.read_bytes())
    assert (data["version"], data["theme"], data["scale"]) == ("9.75.0", theme, scale)
    assert data["viewport"] == {"width": 368, "height": 408}
    for active, state in zip(ORDER, data["states"], strict=True):
        assert state["active"] == active
        assert tuple(f["label"] for f in state["fields"]) == FIELDS
        assert [f["label"] for f in state["fields"] if f["focused"]] == [active.removeprefix("Open ")]
        image = source.with_name(f"{source.stem}-{active}.png")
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
        image = source.with_name(f"{key}-{active}.png")
        zones = matrix.regions(image, scale, source, f"/states/{i}")
        zones.append(dict(name="window", box=[0, 0, 368, 408], probes=[[4, 4]]))
        issues, errors = [], {}
        focus = [n["label"] for n in tree if n["focused"]]
        if focus != [active]:
            issues.append(["focus", focus, active])
        for row in state["fields"]:
            name = row["label"]
            host, = [n for n in tree if n["elementId"] == "field-" + name]
            error = measure(row["box"], host["layoutBounds"])
            errors[name] = error
            if error > 1:
                issues.append([name, "geometry", error])
            x, y, w, h = row["box"]
            zones.append(dict(name=name, box=row["box"], probes=[]))
            samples = [[x+w/2, y+h-1]] if row["focused"] else []
            zones.append(dict(name=name+" border", box=[x, y+h-2, w, 2], probes=samples))
        with Image.open(image) as web, Image.open(matrix.root / image.name) as native:
            assert web.size == native.size == (368 * scale, 408 * scale)
            r, g, b = ImageChops.difference(web.convert("RGB"), native.convert("RGB")).split()
        metrics = regions(dict(scale=scale, regions=zones), ImageChops.lighter(r, ImageChops.lighter(g, b)))
        issues.extend([m["name"], "pixels", m["over8"], m["flatPeak"]] for m in metrics if m["flagged"])
        matrix.report["issues"].extend([key, active, *issue] for issue in issues)
        frames.append(dict(name=active, focus=focus, bounds=errors, regions=metrics))


def run():
    matrix = VisualMatrix("fields", prefix="focus-lines")
    jobs = {}
    for theme in ("light", "dark"):
        for scale in (1, 2):
            key = f"{theme}-{scale}"
            source = matrix.args.reference / f"{key}.json"
            states = reference(source, theme, scale)
            actions = []
            for state in states:
                image = matrix.root / f"{key}-{state['active']}.png"
                actions.extend([{"key": "Tab"}, {"advanceMs": 600}, {"tree": True},
                                {"screenshot": image.as_posix()}])
            matrix.add(key, theme, scale, actions, motion="reduce")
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
