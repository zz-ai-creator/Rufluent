"""Compare menu commands, choice marks and switches in standard and custom palettes."""
import json

from theme_regions import score
from visual_matrix import VisualMatrix, digest


NAMES = ["Actions", "Print", "Help", "Locked", "Forward", "More",
         "Preferences", "Details", "Grid", "List", "Sync", "Notify", "Paused"]
POINTER = ["Print", "Help", "Locked", "More", "Details", "Grid", "Sync", "Notify", "Paused"]


def plan(matrix, theme, scale):
    key = f"{theme}-{scale}"
    source = matrix.args.reference / f"{key}.json"
    record = json.loads(source.read_bytes())
    states = record["states"]
    assert record["version"] == "9.75.0" and record["browser"].startswith("159.")
    assert [s["name"] for s in states] == [
        "custom", *(f"{n}-{p}" for n in POINTER for p in ("hover", "press")), "standard", "restore"]
    assert states[0]["hashes"] != states[-2]["hashes"]
    assert states[0]["hashes"] == states[-1]["hashes"]
    actions, frames = [], []
    for state in states:
        name = state["name"]
        web = source.parent / f"{key}-{name}.png"
        assert state["hashes"] == [digest(web)] * 5
        assert [r["name"] for r in state["rows"]] == NAMES
        if name in ("standard", "restore"):
            actions.extend([{"pointerMove": [48, 32]}, {"pointerDown": [48, 32]},
                            {"pointerUp": [48, 32]}, {"pointerMove": [1, 1]}])
        elif name != "custom":
            target, phase = name.split("-")
            x, y, w, h = states[0]["rows"][NAMES.index(target)]["box"]
            right = target in ("Sync", "Notify", "Paused", "Help")
            point = [x + (w - 16 if right else w / 2), y + h / 2]
            actions.append({"pointerMove" if phase == "hover" else "pointerDown": point})
        frames.append((web, state["rows"]))
        actions.extend([{"advanceMs": 500}, {"tree": True}, {"screenshot": (matrix.root / web.name).as_posix()}])
        if name.endswith("-press"):
            actions.extend([{"pointerMove": [1, 1]}, {"pointerUp": [1, 1]}])
    matrix.add(key, theme, scale, actions, motion="reduce")
    return key, scale, source, actions, frames


def find_parts(tree):
    roles = {"Menu", "MenuItem", "MenuItemCheckbox", "MenuItemRadio"}
    controls = [item for item in tree if item["role"] in roles]
    by_name = {item["label"]: item for item in controls}
    assert len(controls) == len(NAMES) and set(by_name) == set(NAMES)
    assert {name for name, item in by_name.items() if item["role"] == "Menu"} == {"Actions", "Preferences"}
    assert {name for name, item in by_name.items() if item["role"] == "MenuItemRadio"} == {"Grid", "List"}
    assert {name for name, item in by_name.items() if item["role"] == "MenuItemCheckbox"} == {
        "Details", "Sync", "Notify", "Paused"}
    assert {name for name, item in by_name.items() if item["disabled"]} == {"Locked", "Paused"}
    assert {name for name, item in by_name.items() if item["checked"] is True} == {"Details", "Grid", "Sync"}
    assert {name for name, item in by_name.items() if item["checked"] is False} == {"List", "Notify", "Paused"}
    return by_name


def probes(row):
    x, y, width, height = row["box"]
    if row["name"] == "Actions":
        # Center of the one-pixel divider above the split commands.
        return [[x + width / 2, y + height - 39]]
    if row["name"] == "Preferences":
        return []
    points = [[x + width / 2, y + 3]]
    if row["name"] in ("Print", "Locked"):
        points.append([x + 16, y + 16])
    if row["name"] == "Sync":
        points.append([x + width - 38, y + 16])
    return points


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    matrix = VisualMatrix("themes", prefix="menu-themes")
    jobs = [plan(matrix, theme, scale) for theme in ("light", "dark") for scale in (1, 2)]
    results = matrix.run(source="examples/themes/src/Menus.rv")
    for job in jobs:
        score(matrix, results[job[0]], *job, size=(576, 300), find_parts=find_parts, probes=probes)
    matrix.finish()
    print("Issues", len(matrix.report["issues"]), matrix.report["issues"][:2])
    raise SystemExit(int(bool(matrix.report["issues"])))
