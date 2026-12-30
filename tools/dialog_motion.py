"""Compare modal enter, exit and replay to paused Fluent frames."""
import json
import math

from PIL import Image, ImageChops

from visual_matrix import VisualMatrix, digest, region_from_crop


def collect(matrix, theme, scale, motion):
    key = f"{theme}-{scale}-{motion}"
    source = matrix.args.reference / f"{key}.json"
    web = json.loads(source.read_bytes())
    assert web["version"] == "9.75.0"
    states = web["states"]
    times = [0, 1] if motion == "reduce" else [0, 50, 125, 200, 250]
    assert [(s["stage"], s["ms"]) for s in states] == [
        (stage, t) for stage in ("enter", "exit", "reopen") for t in times]
    actions, offsets = [], []
    for s in states:
        stage, ms = s["stage"], s["ms"]
        shot = f"{key}-{stage}-{ms}.png"
        assert s["hashes"] == [digest(source.parent / shot)] * 5
        assert len(s["timing"]) == 3 and all(t["timing"]["duration"] == times[-1] for t in s["timing"])
        if not ms:
            actions.extend({"key": k} for k in {"enter":["Tab","Enter"],"exit":["Escape"],"reopen":["Enter"]}[stage])
        else:
            actions.append({"advanceMs": ms - previous})
        previous = ms
        ended = stage == "exit" and ms == times[-1]
        assert s["metrics"]["focus"] == "Cancel"
        actions.append({"assertFocused": "Open report" if ended else "Cancel"})
        offsets.append((len(actions), shot))
        actions.append({"assertHidden":"Cancel"} if ended else
                       {"inspect":{"label":"Save changes?","role":"Dialog"}})
        actions.append({"screenshot": (matrix.root / shot).as_posix()})
    matrix.add(key, theme, scale, actions, motion)
    return key, scale, source, states, offsets, times[-1], len(actions)


def compare(matrix, data, key, scale, source, states, offsets, duration, steps):
    report = matrix.report
    assert data["ok"]
    assert not data["requiresVm"] and data["behavior"] == "rust"
    assert len(data["steps"]) == steps and all(s["ok"] for s in data["steps"])
    case = report["cases"][key] = {"steps": steps, "frames": {}, "viewport": {}}
    for i, (s, (index, shot)) in enumerate(zip(states, offsets, strict=True)):
        m = s["metrics"]
        x, y, w, h = (m[k] for k in ("x", "y", "width", "height"))
        edge = None
        if s["stage"] != "exit" or s["ms"] != duration:
            box = data["steps"][index]["bounds"]
            observed = (box["x"], box["y"], box["x"]+box["width"], box["y"]+box["height"])
            projected = (math.floor(x*scale),math.floor(y*scale),math.ceil((x+w)*scale),math.ceil((y+h)*scale))
            edge = max(abs(a*scale-b) for a,b in zip(observed, projected, strict=True))
        web = source.parent / shot
        with Image.open(matrix.root / shot) as a, Image.open(web) as b:
            actual, expected = a.convert("RGB"), b.convert("RGB")
        assert actual.size == expected.size == (800*scale,520*scale)
        r, g, b = ImageChops.difference(actual, expected).split()
        diff = ImageChops.lighter(ImageChops.lighter(r,g),b)
        viewport = sum(diff.histogram()[9:])
        case["viewport"][shot] = [viewport, diff.getextrema()[1]]
        if viewport * 100 > diff.width * diff.height:
            report["issues"].append([shot, "viewport", viewport])
        rect = (x-4, y-4, x+w+4, y+h+4)
        probes = [(x+w-8, y+h-9), (40, 260)]
        zones = matrix.regions(web, scale, source, f"/states/{i}")
        zones.append(region_from_crop("surface", rect, probes, round_at_scale=scale))
        crop = diff.crop(tuple(round(v*scale) for v in rect))
        count = sum(crop.histogram()[9:])
        flat = max(diff.getpixel((round(px*scale), round(py*scale))) for px, py in probes)
        case["frames"][shot] = [edge, count, crop.getextrema()[1], flat]
        if edge not in (None,0) or count > crop.width*crop.height*.01 or flat > 1:
            report["issues"].append([shot,edge,count,flat])


def run():
    matrix = VisualMatrix("dialogs", prefix="dialog-motion")
    jobs = [collect(matrix, t, s, m) for t in ("light", "dark") for s in (1, 2)
            for m in ("no-preference", "reduce")]
    results = matrix.run()
    for job in jobs:
        compare(matrix, results[job[0]], *job)
    matrix.finish()
    print("Profiles", len(jobs), "issues", len(matrix.report["issues"]))
    return int(bool(matrix.report["issues"]))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions required")
    raise SystemExit(run())
