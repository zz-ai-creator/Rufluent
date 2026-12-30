"""Check character navigation or submenu hover timing against Fluent UI in Chrome."""
import json
from pathlib import Path
import sys
from menu_matrix import capture, capture_folder, capture_options, scenario_file

args, source = capture_options(sys.argv)
if not __debug__:
    raise RuntimeError("Assertions required")
if args[4:] not in ([], ["--hover"]):
    raise SystemExit("Expected CLI RENDERER REFERENCE [--hover]")
hover = bool(args[4:])
cli, renderer, reference = map(Path, args[1:4])


def focus_target(name):
    if name in ("Actions", "Share"):
        return {"label": name, "role": "Button" if name == "Actions" else "MenuItem"}
    return name


fixture = "Nested" if hover else "Search"
folder, out = capture_folder(source, "menu-hover" if hover else "menu-search")
jobs = []
for theme in ("light", "dark"):
    for scale in (1, 2):
        key = f"{theme}-{scale}"
        web = json.loads((reference / f"{key}.json").read_bytes())
        assert web["version"] == "9.75.0"
        states = web["states"]
        if hover:
            assert [s["focus"] for s in states] == (
                "Share Share Copy Copy Share Share Mail Mail Mail Mail Delete Delete Delete Delete").split()
            actions = [{"key": "Tab"}, {"key": "Enter"}, {"assertFocused": "Copy"}]
            for index, state in enumerate(states):
                opened = 6 <= index < 12
                assert state["expanded"] == str(opened).lower() and not state["events"]
                actions.extend([state["action"], {"assertFocused": focus_target(state["focus"])},
                                {"assertVisible" if opened else "assertHidden": {"label": "Share", "role": "Menu"}},
                                {"assertVisible": "Events ."}])
        else:
            assert [s["focus"] for s in states] == (
                "Actions Copy Duplicate Copy Paste Paste Delete Rename Rename Copy "
                "Duplicate Actions Copy Paste Duplicate Actions").split()
            assert states[2]["text"] == "Clone" and states[-1]["events"] == ["L"]
            actions = []
            for state in states:
                actions.extend([{"key": state["key"]}, {"assertFocused": focus_target(state["focus"])},
                                {"assertVisible" if state["open"] else "assertHidden": {"label": "Actions", "role": "Menu"}},
                                {"assertVisible": "Events " + "".join(state["events"]) + "."}])
        scenario = scenario_file(folder, out, key, actions)
        jobs.append(dict(id=key, theme=theme, scale=scale, scenario=scenario))


entry = ["rufluent-menus", f"examples/menus/src/{fixture}.rv"]
for key, steps in capture(cli, renderer, entry, jobs, folder, out).items():
    print(key, len(steps), flush=True)
