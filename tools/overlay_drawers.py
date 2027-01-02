"""Compare modal drawers with the pinned stable browser recordings."""
import json
from pathlib import Path
import sys

from drawer_matrix import DrawerMatrix
from visual_matrix import digest


def fixture(batch, app, name, config):
    source = app.read_text(encoding="utf-8")
    if name == "start":
        return app
    attrs = f'position="{config.get("position", "start")}" size="{config.get("size", "small")}"'
    text = source.replace('<ROverlayDrawer ', f'<ROverlayDrawer {attrs} ')
    if config.get("alias"):
        text = source.replace("ROverlayDrawer", "RDrawer")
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
    reverse = batch.reverse
    assert list(web["cases"]) == (["start"] if reverse else "start end bottom large full rtl alias".split())
    for name, config in web["cases"].items():
        entry = fixture(batch, app, name, config)
        states = {s["shot"][:-4]: s for s in web["states"] if s["id"] == name}
        assert [s["name"] for s in states.values()] == (
            "tab open save saved cancel wrap back escape afterEscape again close afterClose third outside next".split()
            if name == "start" else ["tab", "open"])
        actions, checks, shots = [], [], {}
        for phase, state in states.items():
            shot = state["shot"]
            action = state["action"]
            if state["name"] in ("afterEscape", "afterClose", "next"):
                assert action == ("Shift+Tab" if reverse else "Tab")
            if isinstance(action, list):
                actions.extend({e: action} for e in ("pointerMove", "pointerDown", "pointerUp"))
            else:
                actions.append({"key": action})
            # Match the React capture after the slide and backdrop transitions.
            actions.append({"advanceMs": 600})
            actions.append({"assertFocused": state["focus"]})
            assert len(state["rows"]) == (8 if state["open"] else 2)
            if state["open"]:
                actions.append({"assertVisible": state["rows"][4]["text"]})
            else:
                actions.append({"assertHidden": "Save"})
            for row in state["rows"]:
                role = {"button": "Button", "h2": "Heading"}.get(row["tag"])
                if row["role"] == "dialog":
                    assert row["modal"] == "true" and row["heading"] == "Report"
                    role = "Dialog"
                if role:
                    label = row.get("heading") or row["text"]
                    checks.append((len(actions), phase, role, label, row))
                    actions.append({"inspect": {"label": label, "role": role}})
            shots[phase] = shot
            actions.append({"screenshot": (batch.root / shot).as_posix()})
        batch.add(entry, f"{key}-{name}", actions, theme, scale, checks=(key, scale, checks, shots, states))


def main():
    batch = DrawerMatrix(overlay=True)
    app = Path("examples/drawers/src/Overlay.rv")
    if not batch.reverse:
        batch.consumer(app.with_name("Controlled.rv"), "controlled.json", "reduce", "Controlled")
        inline = app.with_name("App.rv").read_text(encoding="utf-8").replace("RInlineDrawer", "RDrawer")
        assert inline.count("<RDrawer :open") == 1
        alias = batch.fixture("AliasInline", inline.replace("<RDrawer :open", '<RDrawer drawer-type="inline" :open'))
        batch.consumer(alias, "test.json", "no-preference", "AliasInline")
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
