"""Replay Fluent menu interaction and compare each visible control and popup."""
from context_regions import context_bounds
import hashlib
import json
from pathlib import Path
import sys
from menu_matrix import capture, capture_folder, capture_options, capture_tree, fixture_file, scenario_file
from menu_matrix import selection_history

from PIL import Image, ImageChops

args, source = capture_options(sys.argv)
reuse = None
if "--reuse-fixture" in args:
    i = args.index("--reuse-fixture")
    reuse = Path(args[i + 1]).resolve(strict=True)
    del args[i:i + 2]
if not __debug__:
    raise RuntimeError("Assertions required")
variants = {
    "--persist-choices": ("menu-persist-choices", "PersistChoices"),
    "--persist": ("menu-persist", "Persist"),
    "--split-multiline": ("menu-multiline", "SplitMultiline"),
    "--split": ("menu-split", "Split"),
    "--links": ("menu-links", "Links"),
    "": ("menus", None),
    "--nested": ("nested-menus", "Nested"),
    "--groups": ("menu-groups", "Groups"),
    "--details": ("menu-details", "Details"),
    "--switch-motion": ("menu-switch-motion", "Switches"),
    "--switch-details": ("menu-switch-details", "SwitchDetails"),
    "--switches": ("menu-switches", "Switches"),
    "--choices": ("menu-choices", "Choices"),
    "--choice-details": ("menu-choice-details", "ChoiceDetails"),
}
variant = args[4] if len(args) == 5 else ""
if len(args) not in (4, 5) or variant not in variants:
    raise SystemExit("Expected CLI RENDERER REFERENCE and an optional menu variant")
prefix, example = variants[variant]
details = variant in ("--switch-details", "--details", "--choice-details")
groups = variant == "--groups"
nested = variant == "--nested"
motion = variant == "--switch-motion"
switches = motion or variant in ("--switches", "--switch-details")
persist_choices = variant == "--persist-choices"
choices = persist_choices or switches or variant in ("--choices", "--choice-details")
selection_only = choices and not persist_choices
if reuse and not (variant == "--split" or nested or (choices and not motion and not persist_choices)):
    raise ValueError("This variant has no auxiliary fixture")
cli, renderer, reference = map(Path, args[1:4])
folder, out = capture_folder(source, prefix)
report = {"cli": hashlib.sha256(cli.read_bytes()).hexdigest(), "cases": {}, "issues": []}
roles = {"group": "Group", "button": "Button", "menu": "Menu", "menuitem": "MenuItem",
         "menuitemcheckbox": "MenuItemCheckbox", "menuitemradio": "MenuItemRadio"}
# The browser fixture uses aria-label to identify regions. MenuList's
# accessible name instead follows aria-labelledby to its trigger.
menu_triggers = {"Commands": "Actions", "Share options": "Share", "View options": "View"}


def selector(row):
    label = row["name"]
    return {"label": menu_triggers.get(label, label) if row["role"] == "menu" else label,
            "role": roles[row["role"]]}


phases = "rest tab open down last wrap back home escape arrow choose pointer hoverRename hoverPaste disabled disabledEnter delete again outside reverse space exit".split()


if variant == "--persist":
    phases = ("rest tab open copyEnter copySpace down blocked last rename pointer copyClick normalClose "
              "mode again keepClick keepSpace closeClick reopen end keepEnter prev closeEnter arrow escape").split()
if variant in ("--split", "--split-multiline"):
    phases[5:5] = ["left", "edge", "right", "limit"]
if variant == "--links":
    phases += "reopen first spaceItem cancelOpen cancelClick".split()
if nested:
    phases = "rest tab open down share child link left enter escapeChild right next activate".split()


if motion:
    phases = ["rest", "tab", "open"] + [direction + str(ms) for direction in ("off", "on") for ms in range(0, 201, 50)]
elif persist_choices:
    phases = "rest tab open check reopen end stay prev radio again switch pointer help done arrow escape".split()
elif choices:
    phases = "rest tab open second both first single disabled blocked last choose reopen selected repeat again grid reset".split()
    if switches:
        phases += "mouseOpen tagsHover tagsDown tagsUp iconsHover iconsDown iconsUp notesHover notesDown notesUp escape".split()


def edges(rect):
    x, y = rect["x"], rect["y"]
    return x, y, x + rect["width"], y + rect["height"]


def replay(entry, jobs, suffix=""):
    return capture(cli, renderer, ["rufluent-menus", *entry], jobs, folder, out, suffix)


def plan(theme, scale):
    key = f"{theme}-{scale}"
    web = json.loads((reference / f"{key}.json").read_bytes())
    assert web["version"] == "9.75.0"
    assert [state["name"] for state in web["states"]] == phases
    if variant == "--persist":
        # Keep the two levels of policy independent. After turns on the menu default.
        history = ""
        for state in web["states"]:
            phase = state["name"]
            history += {"copyEnter": "C", "copySpace": "C", "rename": "R", "copyClick": "C",
                        "normalClose": "R", "mode": "A", "keepClick": "R", "keepSpace": "R",
                        "closeClick": "D", "keepEnter": "R", "closeEnter": "D"}.get(phase, "")
            assert state["events"] == list(history), (key, phase, state["events"])
            expected = {"rest": None, "tab": "Actions", "down": "Paste", "blocked": "Paste",
                        "last": "Rename", "rename": "Actions", "normalClose": "Actions", "mode": "After",
                        "keepClick": "Rename", "keepSpace": "Rename", "closeClick": "Actions",
                        "end": "Rename", "keepEnter": "Rename", "prev": "Delete", "closeEnter": "Actions",
                        "escape": "Actions"}.get(phase, "Copy")
            assert state["focus"] == expected, (key, phase, state["focus"])
            assert (state["expanded"] == "true") == (expected not in (None, "Actions", "After"))
    if persist_choices:
        history = []
        for state in web["states"]:
            phase = state["name"]
            value = {"check": "extras=;", "stay": "layout=list;", "radio": "layout=grid;",
                     "switch": "extras=icons;", "help": "H", "done": "D"}.get(phase)
            if value:
                history.append(value)
            expected = {"rest": None, "tab": "View", "check": "View", "end": "List", "stay": "List",
                        "prev": "Grid", "radio": "View", "switch": "View", "help": "Help",
                        "done": "View", "escape": "View"}.get(phase, "Tags")
            assert state["events"] == history and state["focus"] == expected, (key, phase)
            assert (state["expanded"] == "true") == (expected not in (None, "View"))
    if motion:
        # A transition can be paused with a stale compositor frame even when
        # its matrix and five consecutive screenshots already agree.
        snapshots = {s["name"]: s for s in web["states"]}
        for settled, start in (("open", "off0"), ("off200", "on0")):
            indicator = next(r["indicator"] for r in snapshots[settled]["rows"] if r["name"] == "Tags")
            x = indicator["x"] + (30 if settled == "open" else 10)
            y = indicator["y"] + 10
            box = tuple(round(v * scale) for v in (x-8, y-8, x+8, y+8))
            with Image.open(reference / f"{key}-{settled}.png") as a, Image.open(reference / f"{key}-{start}.png") as b:
                assert a.crop(box).convert("RGB").tobytes() == b.crop(box).convert("RGB").tobytes(), (key, start)
    actions, starts = [], {}
    # Offline replay must reconstruct exactly the original observation
    # channels. Scenario bytes and the trace are checked by capture().
    check_events, check_history = selection_only, choices
    if choices and source:
        recorded = json.loads((source / f"{key}.json").read_bytes())
        check_events = selection_only and any("assertEvents" in step for step in recorded)
        check_history = any("assertDataAttribute" in step for step in recorded)
    for state in web["states"]:
        phase = state["name"]
        shot = f"{key}-{phase}.png"
        assert state["frames"] == [hashlib.sha256((reference / shot).read_bytes()).hexdigest()] * 5
        action = state["action"]
        if action and "clickAt" in action:
            actions.extend({edge: action["clickAt"]} for edge in ("pointerMove", "pointerDown", "pointerUp"))
        elif action:
            actions.append(action)
        # Settle the entrance before measuring a separate switch transition.
        if motion:
            if phase == "open":
                actions.append({"advanceMs": 400})
            elif phase.startswith(("off", "on")):
                properties = {"transform", "background-color", "color"}
                properties.update(f"border-{side}-color" for side in ("top", "bottom", "left", "right"))
                assert len(state["curves"]) == len(properties)
                assert {c["property"] for c in state["curves"]} == properties
                assert all(c["duration"] == 200 and c["easing"] == "cubic-bezier(0.33, 0, 0.67, 1)"
                           for c in state["curves"])
                assert state["events"] == (["extras=;"] if phase.startswith("off") else ["extras=;", "extras=tags;"])
                assert state["focus"] == "Tags"
                assert action == ({"key": "Space"} if phase in ("off0", "on0") else {"advanceMs": 50})
        elif persist_choices:
            if phase in {"open", "reopen", "again", "pointer", "arrow"}:
                actions.append({"advanceMs": 1})
        elif switches or phase in ({"open", "reopen", "again"} if choices else {"open", "child", "enter", "right"} if nested else {"open", "arrow", "pointer", "again", "space", "reopen", "cancelOpen"}):
            actions.append({"advanceMs": 1})
        opened = state["expanded"] == "true"
        assert state["hasPopup"] == "menu" and opened == bool(state["panel"])
        child_open = nested and phase in {"child", "link", "enter", "right", "next"}
        if nested:
            assert len(state["rows"]) == (11 if child_open else 8 if opened else 2)
            if opened:
                trigger = next(r for r in state["rows"] if r["name"] == "Share")
                assert trigger["expanded"] == str(child_open).lower() and trigger["hasPopup"] == "menu"
            if not child_open:
                actions.append({"assertHidden": {"label": "Share", "role": "Menu"}})
        elif persist_choices:
            assert len(state["rows"]) == (8 if opened else 1)
        else:
            assert len(state["rows"]) == (9 if groups and opened else 8 if variant in ("--split", "--split-multiline") and opened else 7 if opened else 1 if choices else 2)
        if not opened:
            actions.append({"assertHidden": {"label": "View" if choices else "Actions", "role": "Menu"}})
        history = "".join(state["events"])
        if check_events:
            actions.append(selection_history(state["events"]))
        if check_history:
            actions.append({"assertDataAttribute": {"id": "settings", "name": "data-history", "value": history}})
        elif not check_events:
            actions.append({"assertVisible": "Events " + history + "."})
        starts[phase] = len(actions)
        actions.extend({"inspect": selector(row)} for row in state["rows"])
        actions.append({"screenshot": (folder/shot).as_posix()})
    scenario = scenario_file(folder, out, key, actions)
    job = dict(id=key, theme=theme, scale=scale, scenario=scenario,
               motion="no-preference" if motion else "reduce")
    return job, web, starts


def compare(job, web, starts, steps, extra):
    key, scale = job["id"], job["scale"]
    if variant == "--split":
        assert len(extra) == 33
        report.setdefault("nestedSteps", {})[key] = len(extra)
    if nested:
        inspected = [s["semantics"] for s in extra if s["action"] == "inspect"]
        assert [(s["name"], s["expanded"]) for s in inspected] == [
            ("Share", False), ("Share", True), ("Restricted", False),
            ("Restricted", False), ("Cancel", False), ("Locked", False)]
        for s in inspected:
            assert s["role"] == "MenuItem" and s["hasPopup"] and s["focused"], s
            assert s["disabled"] == (s["name"] == "Locked"), s
        report.setdefault("subTriggerSteps", {})[key] = len(extra)
    if choices and not motion and not persist_choices:
        report.setdefault("controlledSteps", {})[key] = len(extra)
    case = report["cases"][key] = {"steps": len(steps), "maxEdge": 0, "boxes": 0, "regions": {}}
    for state in web["states"]:
        phase = state["name"]
        shot = f"{key}-{phase}.png"
        actual, expected = [Image.open(path/shot).convert("RGB") for path in (folder, reference)]
        assert actual.size == expected.size == (400*scale, 320*scale)
        red, green, blue = ImageChops.difference(actual, expected).split()
        diff = ImageChops.lighter(ImageChops.lighter(red, green), blue)
        if choices:
            over = sum(diff.histogram()[9:])
            case.setdefault("viewport", {})[phase] = [over, diff.getextrema()[1]]
            if over > diff.width * diff.height * .01:
                report["issues"].append([key, phase, "viewport", "pixels", over])
        regions = case["regions"][phase] = {}
        if "relations" in state:
            labels = [r["name"] for r in state["rows"] if r["role"] == "menu"]
            assert [r["region"] for r in state["relations"]] == labels
            for relation in state["relations"]:
                assert relation["id"] and relation["name"] == menu_triggers[relation["region"]]

        for offset, row in enumerate(state["rows"]):
            step = steps[starts[phase]+offset]
            label = row["name"]
            sem = step["semantics"]
            assert (sem["name"], sem["role"], sem["disabled"], sem["accessibilityHidden"]) == (
                selector(row)["label"], roles[row["role"]], row["disabled"], False), (key,phase,label,sem)
            if row["role"] == "menu":
                owner = menu_triggers[label]
                matches = [steps[starts[phase]+i]["semantics"] for i, candidate in enumerate(state["rows"])
                           if candidate["name"] == owner and candidate["role"] in ("button", "menuitem")]
                assert len(matches) == 1 and matches[0]["elementId"], (phase, owner)
                assert sem["labelledBy"] == matches[0]["elementId"], (phase, owner, sem)
            if (variant == "--links" or persist_choices) and row["role"] == "menuitem":
                assert row["href"] == "#" + label.lower()
                assert sem["href"] == row["href"], step
            if choices and row["role"] in ("menuitemcheckbox", "menuitemradio"):
                assert sem["checked"] is (row["checked"] == "true"), (phase, label, sem)
            if (switches or (persist_choices and label == "Icons")) and row["role"] == "menuitemcheckbox":
                indicator = row["indicator"]
                assert indicator["width"] == 40 and indicator["height"] == 20
                assert indicator["viewBox"] == "0 0 20 20" and indicator["path"]
                track = diff.crop(tuple(round(v * scale) for v in edges(indicator)))
                over = sum(track.histogram()[9:])
                case.setdefault("indicators", {}).setdefault(phase, {})[label] = [over,track.getextrema()[1]]
                if over > track.width * track.height * .01:
                    report["issues"].append([key,phase,label,"indicator",over])
            if label in ("Actions", "View"):
                assert sem["expanded"] is (state["expanded"] == "true") and sem["hasPopup"]
            if nested and label == "Share":
                assert sem["expanded"] is (row["expanded"] == "true") and sem["hasPopup"], sem
            if sem["focused"] != (state["focus"] == label):
                report["issues"].append([key, phase, label, "focus", sem["focused"], state["focus"]])
            delta = max(abs(a-b) for a,b in zip(edges(row), edges(step["layoutBounds"])))
            case["maxEdge"] = max(case["maxEdge"], delta)
            case["boxes"] += 1
            if delta > 1:
                report["issues"].append([key, phase, label, "layout", delta])
            if details and row["role"].startswith("menuitem"):
                slots = row["slots"]
                assert len(slots) == (3 if choices and label not in ("Tags", "List") else 4)
                parts = ("icon", "caption", "shortcut")
                if switches and row["role"] == "menuitemcheckbox":
                    # The trailing track already has its own independent comparison.
                    assert slots[-1][3:5] == [40, 20]
                    slots = slots[:-1]
                else:
                    assert slots[0][3:5] == [16, 16]
                    parts = ("mark", *parts)
                assert slots[parts.index("icon")][3:5] == [20, 20]
                assert slots[parts.index("caption")][4] == (34 if label in ("Copy", "Paste", "Tags", "List") else 20)
                for part, (_, x, y, w, h, *_style) in zip(parts, slots):
                    slot = diff.crop(tuple(round(v * scale) for v in (x, y, x + w, y + h)))
                    over = sum(slot.histogram()[9:])
                    case.setdefault("slots", {}).setdefault(phase, {}).setdefault(label, {})[part] = [over, slot.getextrema()[1]]
                    if over > slot.width * slot.height * .01:
                        report["issues"].append([key, phase, label, part, over])
            if row["role"] == "group" and variant in ("--split", "--split-multiline"):
                assert label == "Edit actions" and not sem["focused"]
                first, second = state["rows"][offset+1:offset+3]
                assert first["name"] == "Delete" and second["name"] == "Rename"
                assert first["x"] + first["width"] == second["x"]
                if variant == "--split-multiline":
                    assert (first["height"], second["height"]) == (46, 46)
                    assert second["y"] == first["y"]
                else:
                    assert first["y"] == second["y"]
            elif row["role"] == "group":
                assert sem["labelledBy"] and not sem["focused"]
                # The title occupies the space above the first command. Check its
                # own region so a taller group cannot dilute a typography error.
                first = state["rows"][offset + 1]
                assert first["role"] == "menuitem" and first["y"] - row["y"] == 32
                left, top, right, _ = edges(row)
                title = diff.crop(tuple(round(v * scale) for v in (left, top, right, first["y"])))
                over = sum(title.histogram()[9:])
                case.setdefault("titles", {}).setdefault(phase, {})[label] = [over, title.getextrema()[1]]
                if over > title.width * title.height * .01:
                    report["issues"].append([key, phase, label, "title", over])
            crop = row
            if row["role"] == "menu":
                crop = state["panels"][1] if label == "Share options" else state["panel"]
            x,y,r,b = edges(crop)
            region = diff.crop(context_bounds(diff.size, scale, (x, y, r, b), 4))
            hist = region.histogram()
            count = sum(hist[9:])
            # A clear interior fill near the trailing edge, outside the caption and chevron.
            flat = diff.getpixel((round((r-6)*scale),round((y+6)*scale)))
            regions[label] = [sum(hist[1:]), count, region.getextrema()[1], flat]
            if flat > 1:
                report["issues"].append([key,phase,label,"flat",flat])
            if count > region.width * region.height * .01:
                report["issues"].append([key,phase,label,"pixels",count])
    print(key,len(steps),case["maxEdge"],len(report["issues"]),flush=True)
    (out/"report.json").write_text(json.dumps(report,indent=2))


def read_tree(entry, filename):
    return capture_tree(cli, renderer, entry, folder / filename, recheck=folder != out)


if details:
    tree = read_tree("ItemNames", "item-names.json")
    names = [node["label"] for node in tree["elements"] if node["role"] == "MenuItem"]
    assert names == ["Copy To clipboard Ctrl+C", "X Remove", "Add", "Rename"], names
    if not choices:
        assert names == json.loads((reference / "item-names.json").read_bytes())
    report["itemNames"] = names


if groups:
    tree = read_tree("GroupNames", "group-names.json")
    nodes = tree["elements"]
    sections = [node for node in nodes if node["role"] == "Group"]
    assert [node["label"] for node in sections] == ["Tools", "Tools", "", ""]
    # A mounted but empty header remains a valid ID reference.
    assert sections[2]["labelledBy"] is None
    linked = [sections[0], sections[1], sections[3]]
    ids = [node["labelledBy"] for node in linked]
    assert all(ids) and len(set(ids)) == 3
    for section, header in zip(linked, ids):
        target, = [node for node in nodes if node["elementId"] == header]
        assert target["bounds"]["y"] == section["bounds"]["y"]
    report["groupNames"] = [node["label"] for node in sections]


plans = [plan(theme, scale) for theme in ("light", "dark") for scale in (1, 2)]
jobs = [item[0] for item in plans]
entry = [f"examples/menus/src/{example}.rv"] if example else []
results = replay(entry, jobs)
fixture = None
if variant == "--split":
    fixture, suffix = "SplitNested", "split-nested"
elif nested:
    fixture, suffix = "SubTrigger", "sub-trigger"
elif choices and not motion and not persist_choices:
    fixture, suffix = ("ControlledSwitches" if switches else "Controlled"), "controlled"
if fixture:
    auxiliary = reuse or folder
    scenario = fixture_file(auxiliary, out, Path(f"examples/menus/{suffix}.json"))
    extra_jobs = [dict(j, id=f"{j['id']}-{suffix}", scenario=str(scenario)) for j in jobs]
    extras = capture(cli, renderer, ["rufluent-menus", f"examples/menus/src/{fixture}.rv"],
                     extra_jobs, auxiliary, out, "-" + suffix)
    if reuse:
        report["reusedFixture"] = str(reuse)
for job, web, starts in plans:
    key = job["id"]
    compare(job, web, starts, results[key], extras[f"{key}-{suffix}"] if fixture else None)
sys.exit(int(bool(report["issues"])))
