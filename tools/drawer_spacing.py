"""Score section layout, including RTL, in a stationary drawer with theme overrides."""
import json

from theme_regions import score
from visual_matrix import VisualMatrix, digest


NAMES = ["Back", "Report", "Close", "Content", "Save", "Cancel", "Standalone"]
MODES = ["standard", "custom", "custom-rtl", "standard-rtl", "restore"]


def parts(nodes):
    # Each measured element has a single direct text child. The child's line
    # box can be smaller than its container, especially in the standalone body.
    found = {}
    for index, node in enumerate(nodes):
        name = node["text"]
        if name not in NAMES:
            continue
        assert index and node["type"] == "text" and name not in found
        parent = nodes[index - 1]
        assert parent["type"] == ("h2" if name == "Report" else "div")
        assert parent["template"] + 1 == node["template"]
        found[name] = parent
    assert set(found) == set(NAMES)
    return found


def samples(matrix, key):
    path = matrix.args.reference / (key + ".json")
    data = json.loads(path.read_bytes())
    assert data["version"] == "9.75.0" and data["browser"].startswith("159.")
    steps, frames = [], []
    for mode, state in zip(MODES, data["states"], strict=True):
        png = matrix.args.reference / f"{key}-{mode}.png"
        assert mode == state["mode"] and state["hashes"] == [digest(png)] * 5
        assert [r["name"] for r in state["rows"]] == NAMES
        steps.extend(state["actions"])
        steps.extend([{"advanceMs": 600}, {"tree": True}, {"screenshot": (matrix.root / png.name).as_posix()}])
        frames.append((png, state["rows"]))
    assert frames[0][1] == frames[-1][1] and digest(frames[0][0]) == digest(frames[-1][0])
    return path, steps, frames


def probes(row):
    if row["name"] == "Standalone":
        x, y, w, h = row["box"]
        return [(x + w / 2, y + h - 4)]
    return []


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    m = VisualMatrix("drawers", prefix="drawer-spacing")
    cases = {}
    for theme in ("light", "dark"):
        for scale in (1, 2):
            key = f"{theme}-{scale}"
            cases[key] = samples(m, key)
            m.add(key, theme, scale, cases[key][1], motion="reduce")
    for key, result in m.run(source="examples/drawers/src/Spacing.rv").items():
        path, actions, frames = cases[key]
        score(m, result, key, int(key[-1]), path, actions, frames, size=(360, 452),
              find_parts=parts, probes=probes)
        if digest(m.root / frames[0][0].name) != digest(m.root / frames[-1][0].name):
            m.report["issues"].append([key, "restore"])
    m.finish()
    print("Issues", len(m.report["issues"]), m.report["issues"][:3])
    raise SystemExit(int(bool(m.report["issues"])))
