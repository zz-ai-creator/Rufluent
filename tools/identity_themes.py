"""Check the Fluent identity palettes and their consumers across provider changes."""
import json

from theme_regions import score
from visual_matrix import VisualMatrix, digest, static_template_order


AVATARS = ["Ada Lovelace", "Bob King", "Ella Webb", "Jan Liu", "Chris Park", "Joe Lake", "Joy Lane"]
BADGES = ["Nested", "Brand", "7", "Ready", "Alert", "Wait"]
NAMES = ["Change palette", *AVATARS[:4], *BADGES, *AVATARS[4:]]


def plan(matrix, theme, scale):
    key = f"{theme}-{scale}"
    source = matrix.args.reference / f"{key}.json"
    record = json.loads(source.read_bytes())
    states = record["states"]
    assert record["version"] == "9.75.0" and record["browser"].startswith("159.")
    assert [s["name"] for s in states] == ["custom", "standard", "restore"]
    assert states[0]["hashes"] == states[2]["hashes"] != states[1]["hashes"]
    actions, frames = [], []
    for state in states:
        web = source.parent / f"{key}-{state['name']}.png"
        assert state["hashes"] == [digest(web)] * 5
        assert [r["name"] for r in state["rows"]] == NAMES
        if frames:
            actions.extend([{"pointerMove": [180, 32]}, {"pointerDown": [180, 32]},
                            {"pointerUp": [180, 32]}, {"pointerMove": [1, 1]}, {"advanceMs": 500}])
        frames.append((web, state["rows"]))
        actions.extend([{"tree": True}, {"screenshot": (matrix.root / web.name).as_posix()}])
    matrix.add(key, theme, scale, actions)
    return key, scale, source, actions, frames


def find_parts(tree):
    items = static_template_order(tree)
    button, = [n for n in items if n["role"] == "Button" and n["label"] == NAMES[0]]
    avatars = [n for n in items if n["role"] == "Image"]
    assert [n["label"] for n in avatars] == AVATARS
    badges = []
    for label in BADGES:
        i, = [i for i, n in enumerate(items) if n["type"] == "span" and n["label"] == label]
        box, text, stroke = items[i-1:i+2]
        assert box["type"] == stroke["type"] == "div"
        assert stroke["accessibilityHidden"] and not text["accessibilityHidden"]
        assert box["layoutBounds"] == stroke["layoutBounds"]
        badges.append(box)
    return dict(zip(NAMES, [button, *avatars[:4], *badges, *avatars[4:]], strict=True))


def probes(row):
    x, y, width, _ = row["box"]
    if row["name"] in AVATARS:
        return [[x + width / 2, y + 4]]
    if row["name"] in BADGES:
        return [[x + width / 2, y + 3]]
    return []


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    matrix = VisualMatrix("themes", prefix="identity-themes")
    jobs = [plan(matrix, theme, scale) for theme in ("light", "dark") for scale in (1, 2)]
    results = matrix.run(source="examples/themes/src/Identity.rv")
    for job in jobs:
        score(matrix, results[job[0]], *job, size=(360, 248), find_parts=find_parts, probes=probes)
    matrix.finish()
    print("Issues", len(matrix.report["issues"]), matrix.report["issues"][:2])
    raise SystemExit(int(bool(matrix.report["issues"])))
