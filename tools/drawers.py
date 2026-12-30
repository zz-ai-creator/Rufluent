"""Compare inline drawers with the pinned stable browser recordings."""
import json
from pathlib import Path
import sys

from drawer_matrix import DrawerMatrix
from visual_matrix import digest


def fixture(batch, app, name, config):
    source = app.read_text(encoding="utf-8")
    if name == "start":
        return app
    position = config.get("position", "start")
    attrs = f'position="{position}" size="{config.get("size", "small")}"'
    if config.get("separator"):
        attrs += ' :separator="true"'
    text = source.replace('<RInlineDrawer ', f'<RInlineDrawer {attrs} ')
    if position in ("end", "bottom"):
        work, = [line for line in text.splitlines() if 'class="work"' in line]
        text = text.replace(work, "").replace("      <RInlineDrawer ", work + "\n      <RInlineDrawer ")
    if position == "bottom":
        text = text.replace("flex-direction: row", "flex-direction: column", 1)
    if config.get("plain"):
        text = text[:text.index("        <RDrawerHeader>")] + text[text.index("        <RDrawerBody>"):]
        text = text[:text.index("        <RDrawerFooter>")] + text[text.index("      </RInlineDrawer>"):]
    if config.get("rtl"):
        text = text.replace('class="workspace"', 'class="workspace" dir="rtl"')
    return batch.fixture(name, text)


def plan(batch, app, theme, scale):
    reference = batch.args.reference
    key = f"{theme}-{scale}"
    metadata = reference / (key + ".json")
    batch.references[metadata.name] = digest(metadata)
    web = json.loads(metadata.read_bytes())
    assert web["version"] == "9.75.0"
    states = {s["name"]: s for s in web["states"]}
    assert list(states) == "start saved reset closed reopened stationaryMove cancelled end bottom large full rtl".split()
    assert list(web["cases"]) == ["start", "end", "bottom", "large", "full", "rtl"]
    for name, config in web["cases"].items():
        entry = fixture(batch, app, name, config)
        actions, checks, shots = [{"advanceMs": 1}], [], {}
        for phase in list(states)[:7] if name == "start" else [name]:
            state = states[phase]
            shot = f"{key}-{phase}.png"
            if phase == "stationaryMove":
                assert state["action"]["pointerMove"] == states["reopened"]["action"]["clickAt"]
                actions.append(state["action"])
            elif state["action"]:
                actions.extend({event: state["action"]["clickAt"]} for event in ("pointerMove", "pointerDown", "pointerUp"))
                actions.append({"advanceMs": 1})
            actions.append({"assertFocused": state["focus"]})
            if phase in ("closed", "cancelled"):
                actions.append({"assertHidden": "Saved 0"})
            else:
                actions.append({"assertVisible": "Saved 1" if phase == "saved" else "Saved 0"})
            for row in state["rows"]:
                role = {"button": "Button", "nav": "Navigation", "h2": "Heading"}.get(row["tag"])
                if role:
                    label = "History" if role == "Navigation" else row["text"]
                    checks.append((len(actions), phase, role, label, row))
                    actions.append({"inspect": label})
            shots[phase] = shot
            actions.append({"screenshot": (batch.root / shot).as_posix()})
        batch.add(entry, f"{key}-{name}", actions, theme, scale, checks=(key, scale, checks, shots, states))


def main():
    batch = DrawerMatrix(overlay=False)
    app = Path("examples/drawers/src/App.rv")
    batch.consumer(app, "test.json", "no-preference", "test")
    batch.consumer(app.with_name("Lifecycle.rv"), "lifecycle.json", "no-preference", "lifecycle")
    for theme in ("light", "dark"):
        for scale in (1, 2):
            plan(batch, app, theme, scale)
    return batch.finish()


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (AssertionError, OSError, ValueError, KeyError, IndexError, RuntimeError, TypeError) as exc:
        print("Drawer verification failed", repr(exc), file=sys.stderr)
        sys.exit(2)
