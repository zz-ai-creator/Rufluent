"""Replay standard, custom and RTL spacing states with the shared region gates."""
import json

from theme_regions import score
from visual_matrix import VisualMatrix, digest


MODES = ["standard", "custom", "custom-rtl", "standard-rtl", "restore"]


def samples(matrix, key, names, keyboard, focus_targets, modes=MODES):
    path = matrix.args.reference / (key + ".json")
    data = json.loads(path.read_bytes())
    assert data["version"] == "9.75.0" and data["browser"].startswith("159.")
    steps, frames = [], []
    for mode, state in zip(keyboard or focus_targets or modes, data["states"], strict=True):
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


def switch_misses(actions, steps, modes=MODES):
    """Check the reference click against Next *before* each layout change."""
    previous = None
    presses = []
    misses = []
    frame = 0
    for action, step in zip(actions, steps, strict=True):
        for kind in ("pointerDown", "pointerUp"):
            if kind in action:
                assert len(action) == 1
                presses.append((kind, action[kind]))
        if "tree" not in action:
            continue
        if previous is None:
            assert not presses
        else:
            assert [kind for kind, _ in presses] == ["pointerDown", "pointerUp"]
            assert presses[0][1] == presses[1][1]
            x, y = presses[0][1]
            buttons = [n for n in previous if n["role"] == "Button" and n["label"] == "Next"]
            boxes = [n["bounds"] for n in buttons]
            if len(boxes) != 1 or not (
                boxes[0]["x"] <= x < boxes[0]["x"] + boxes[0]["width"]
                and boxes[0]["y"] <= y < boxes[0]["y"] + boxes[0]["height"]
            ):
                misses.append([modes[frame], "switch-target", [x, y], boxes])
        previous = step["elements"]
        presses.clear()
        frame += 1
    assert frame == len(modes) and not presses
    return misses


def verify(package, prefix, source, size, names, parts, probes=lambda _: [], *, keyboard=(), focus_targets=None,
           extra_modes=()):
    if not __debug__:
        raise RuntimeError("Enable assertions")
    assert not extra_modes or not (keyboard or focus_targets)
    modes = [*MODES[:-1], *extra_modes, MODES[-1]]
    assert len(set(modes)) == len(modes)
    m = VisualMatrix(package, prefix=prefix)
    cases = {}
    for theme in ("light", "dark"):
        for scale in (1, 2):
            key = f"{theme}-{scale}"
            cases[key] = samples(m, key, names, keyboard, focus_targets, modes)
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
        else:
            m.report["issues"].extend([key, *miss] for miss in switch_misses(actions, result["steps"], modes))
            if digest(m.root / frames[0][0].name) != digest(m.root / frames[-1][0].name):
                m.report["issues"].append([key, "restore"])
    m.finish()
    print("Issues", len(m.report["issues"]), m.report["issues"][:3])
    raise SystemExit(int(bool(m.report["issues"])))
