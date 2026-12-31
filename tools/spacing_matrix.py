"""Replay standard, custom and RTL spacing states with the shared region gates."""
import json

from theme_regions import score
from visual_matrix import VisualMatrix, digest


MODES = ["standard", "custom", "custom-rtl", "standard-rtl", "restore"]


def samples(matrix, key, names, keyboard, focus_targets):
    path = matrix.args.reference / (key + ".json")
    data = json.loads(path.read_bytes())
    assert data["version"] == "9.75.0" and data["browser"].startswith("159.")
    steps, frames = [], []
    for mode, state in zip(keyboard or focus_targets or MODES, data["states"], strict=True):
        png = matrix.args.reference / f"{key}-{mode}.png"
        assert mode == state["mode"] and state["hashes"] == [digest(png)] * 5
        assert [r["name"] for r in state["rows"]] == names
        if keyboard:
            # Three columns share accessible names. Verify the focused node
            # against its column in the captured tree, not a label-only query.
            assert state["actions"] == [{"key": "Tab"}, {"assertFocused": mode}]
            steps.append({"key": "Tab"})
        else:
            steps.extend(state["actions"])
        steps.extend([{"advanceMs": 600}, {"tree": True}, {"screenshot": (matrix.root / png.name).as_posix()}])
        frames.append((png, state["rows"]))
    if not keyboard and not focus_targets:
        assert frames[0][1] == frames[-1][1] and digest(frames[0][0]) == digest(frames[-1][0])
    return path, steps, frames


def verify(package, prefix, source, size, names, parts, probes=lambda _: [], *, keyboard=(), focus_targets=None):
    if not __debug__:
        raise RuntimeError("Enable assertions")
    m = VisualMatrix(package, prefix=prefix)
    cases = {}
    for theme in ("light", "dark"):
        for scale in (1, 2):
            key = f"{theme}-{scale}"
            cases[key] = samples(m, key, names, keyboard, focus_targets)
            m.add(key, theme, scale, cases[key][1], motion="reduce")
    for key, result in m.run(source=source).items():
        path, actions, frames = cases[key]
        score(m, result, key, int(key[-1]), path, actions, frames, size=size,
              find_parts=parts, probes=probes)
        if keyboard or focus_targets:
            trees = (s["elements"] for s in result["steps"] if s["action"] == "tree")
            for mode, nodes in zip(keyboard or focus_targets, trees, strict=True):
                focused = [n for n in nodes if n["focused"]]
                expected = parts(nodes)["0-" + mode] if keyboard else focus_targets[mode](nodes)
                if focused != [expected]:
                    m.report["issues"].append([key, mode, "focus", [n["template"] for n in focused]])
        elif digest(m.root / frames[0][0].name) != digest(m.root / frames[-1][0].name):
            m.report["issues"].append([key, "restore"])
    m.finish()
    print("Issues", len(m.report["issues"]), m.report["issues"][:3])
    raise SystemExit(int(bool(m.report["issues"])))
