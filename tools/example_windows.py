"""Run native Rust example scenarios and check every standalone example window."""
import argparse
import csv
import hashlib
import json
import ruvis_pin
import math
import os
import re
from pathlib import Path
import subprocess
import sys
import tempfile
import tomllib


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, data):
    path.write_bytes(json.dumps(data, ensure_ascii=False, indent=2).encode())


def package_inputs(base):
    """Include local templates, Rust sources and assets, even dynamic image paths."""
    paths = [base / "Cargo.toml", *sorted((base / "src").rglob("*"))]
    return {p.relative_to(base).as_posix(): digest(p) for p in paths if p.is_file()}


def check_inputs(job, scenario):
    base = Path(job["packageRoot"])
    current = package_inputs(base)
    expected = job["inputs"]
    changed = sorted(key for key in current.keys() | expected.keys()
                     if current.get(key) != expected.get(key))
    if changed:
        raise ValueError(f"Changed inputs under {base}: {changed}")
    if digest(scenario) != job["scenarioHash"]:
        raise ValueError(f"Changed scenario: {scenario}")


def plan(catalog):
    members = tomllib.loads(Path("Cargo.toml").read_text(encoding="utf8"))["workspace"]["members"]
    for member in sorted(members):
        if not member.startswith("examples/"):
            continue
        base = Path(member)
        inputs = package_inputs(base)
        package = tomllib.loads((base / "Cargo.toml").read_text(encoding="utf8"))["package"]
        metadata = package["metadata"]["ruvue"]
        main = base / metadata["entry"]
        scenario = base / metadata["scenario"]
        extra = []
        for candidate in sorted((base / "src").rglob("*.rv")):
            if candidate == main:
                continue
            text = candidate.read_text(encoding="utf8")
            markup = re.split(r"<(?:script|style)\b", text, maxsplit=1)[0]
            if re.search(r"<template\s+[^>]*\btitle=", re.sub(r"<!--.*?-->", "", markup, flags=re.S)):
                extra.append(candidate)
        for path in [main, *extra]:
            source = path.as_posix()
            names = sorted(name for name in catalog["publicEntries"]
                           if source in catalog["templateReferences"]["R" + name]["examples"])
            yield dict(package=package["name"], source=source, sha256=digest(path), components=names,
                       packageRoot=base.as_posix(), inputs=inputs,
                       scenario=scenario.as_posix() if path == main else None)


SUPPLEMENTAL = {"examples/providers/src/Triggers.rv": ("TriggersDisabled.json",)}


def additional_scenarios(jobs):
    """Pair standalone windows with their primary and supplemental scenarios."""
    used = set()
    for job in jobs:
        if job["scenario"] is not None:
            continue
        source = Path(job["source"])
        if source.parent.name != "src":
            continue
        path = source.parent.parent / (source.stem + ".json")
        extra = SUPPLEMENTAL.get(source.as_posix(), ())
        if not path.is_file() and not extra:
            continue
        for scenario in [path, *(path.with_name(name) for name in extra)]:
            resolved = scenario.resolve(strict=True)
            assert resolved not in used, scenario
            used.add(resolved)
            yield dict(job, scenario=scenario.as_posix(),
                       caseId=job["source"] if scenario == path else scenario.as_posix())


def verify(job, commands, result):
    assert result["ok"] and result["engine"] == "native" and result["backend"] == "ruvis"
    assert result["behavior"] == "rust" and not result["requiresVm"]
    assert Path(result["entry"]).resolve() == Path(job["source"]).resolve(), result["entry"]
    assert commands and len(result["steps"]) == len(commands)
    if job["scenario"] is None:
        assert [s["action"] for s in result["steps"]] == ["advanceMs", "tree"] * 2
    for command, step in zip(commands, result["steps"], strict=True):
        assert step["ok"] and step["action"] == next(iter(command)), command
        if step["action"] != "tree":
            continue
        assert all(math.isfinite(step[k]) and step[k] > 0 for k in ("width", "height"))
        nodes = step["elements"]
        assert len(nodes) > 1, "Empty tree"
        for key in ("id", "elementId"):
            values = [node[key] for node in nodes if node[key] is not None]
            assert len(values) == len(set(values)), f"Duplicate {key}"
        for node in nodes:
            for key in ("bounds", "layoutBounds"):
                rect = node[key]
                assert all(math.isfinite(rect[k]) for k in ("x", "y", "width", "height"))
                assert min(rect["width"], rect["height"]) >= 0, (node["id"], rect)
    if job["scenario"]:
        scenario = Path(job["scenario"]).as_posix()
        if scenario in ("examples/providers/Triggers.json", "examples/providers/TriggersDisabled.json"):
            verify_triggers(result["steps"], commands, scenario.endswith("Disabled.json"))
        if scenario == "examples/checkboxes/Indicators.json":
            verify_indicators(result["steps"], commands)
        check = {
            "examples/tags/Filters.json": verify_filters,
            "examples/avatars/Identity.json": verify_identity,
            "examples/nav/Decorations.json": verify_decorations,
            "examples/tables/SortIcons.json": verify_sort_icons,
            "examples/overflow/Paired.json": verify_paired_overflow,
            "examples/providers/PortalNotices.json": verify_portal_notices,
            "examples/nav/Workspaces.json": verify_workspaces,
            "examples/tree/Both.json": verify_tree_reset,
        }.get(scenario)
        if check:
            check(result["steps"])


def verify_filters(steps):
    trees = [step["elements"] for step in steps if step["action"] == "tree"]
    focus = [None, "Scope", "Scope", "Inbox", "Inbox", "Archive", "Archive",
             "Ada Reviewer", "Ada Reviewer", "Remove Rust", "Remove CSS"]
    for i, (nodes, active) in enumerate(zip(trees, focus, strict=True)):
        def unique(field, value):
            matches = [n for n in nodes if n[field] == value]
            assert len(matches) == 1, (i, field, value)
            return matches[0]

        assert [n["label"] for n in nodes if n["focused"]] == ([active] if active else [])
        assert all(n["role"] in ("Button", "Select", "Option") for n in nodes if n["focused"])
        select = unique("role", "Select")
        assert select["label"] == "Scope" and select["value"] == ("All" if i < 2 else "Mine")
        arrow = unique("text", "▾")
        assert arrow["accessibilityHidden"]
        field, icon = select["bounds"], arrow["bounds"]
        assert field["x"] + field["width"] / 2 < icon["x"]
        assert icon["x"] + icon["width"] <= field["x"] + field["width"]
        assert unique("role", "ListBox")["label"] == "Folders"
        options = [n for n in nodes if n["role"] == "Option"]
        assert {n["label"]: n["selected"] for n in options} == {"Inbox": i >= 4, "Archive": i >= 6}
        assert len(options) == 2
        assert all(not n["accessibilityHidden"] for n in options)
        if active in ("Inbox", "Archive"):
            assert [n["label"] for n in options if n["focused"]] == [active]
        check = unique("role", "Checkbox")
        assert not check["focused"] and check["checked"] is (i >= 4)
        assert check["bounds"]["y"] == unique("text", "Inbox")["bounds"]["y"]
        person = unique("label", "Ada Reviewer")
        assert person["role"] == "Button" and person["ariaPressed"] is (i >= 8)
        title, subtitle = [unique("text", text)["bounds"] for text in ("Ada", "Reviewer")]
        assert title["y"] + title["height"] <= subtitle["y"]
        assert subtitle["y"] + subtitle["height"] <= person["bounds"]["y"] + person["bounds"]["height"]
        topics = ["CSS"] if i == 10 else ["Rust", "CSS"]
        assert sorted(n["label"] for n in nodes if n["role"] == "Button") == sorted(
            ["Ada Reviewer"] + ["Remove " + topic for topic in topics])
        marks = [n for n in nodes if n["text"] == "×"]
        assert len(marks) == len(topics) and all(n["accessibilityHidden"] for n in marks)
        for topic in topics:
            button = unique("label", "Remove " + topic)["bounds"]
            text = unique("text", topic)["bounds"]
            assert sum(text["x"] + text["width"] <= m["bounds"]["x"] and
                       m["bounds"]["x"] + m["bounds"]["width"] <= button["x"] + button["width"]
                       for m in marks) == 1
        history = "Actions" + (" scope=mine" if i >= 2 else "")
        history += (" person=ada" if i >= 8 else "") + (" removed=rust" if i == 10 else "")
        unique("text", history)
        for n in [arrow, *marks]:
            assert n["bounds"]["width"] > 0 and n["bounds"]["height"] > 0


def verify_identity(steps):
    trees = [step["elements"] for step in steps if step["action"] == "tree"]
    assert len(trees) == 4
    for i, nodes in enumerate(trees):
        compact = i == 2
        avatars = [n for n in nodes if n["role"] == "Image"]
        assert [n["label"] for n in avatars] == ["Guest online", "Ada Lee", "Shared account"]
        assert all(not n["accessibilityHidden"] for n in avatars)
        guest, initials, shared = [n["bounds"] for n in avatars]
        assert guest["x"] < initials["x"] < shared["x"]
        assert all(n["bounds"]["width"] == n["bounds"]["height"] == 48 for n in avatars)
        photos = [n for n in nodes if n["type"] == "img"]
        assert [n["bounds"] for n in photos] == ([] if compact else [shared])
        assert all(n["role"] is None and not n["label"] for n in photos)
        group, = [n for n in nodes if n["role"] == "Group"]
        assert group["label"].strip() == "Connected" and not group["accessibilityHidden"]
        body, = [n for n in nodes if n["text"] == "Connected Accounts are online."]
        assert not body["accessibilityHidden"]
        assert not any(n["type"] == "svg" or n["text"] == "◇" for n in nodes)
        decorations = {"★": guest, "●": guest, "AL": initials}
        if compact:
            decorations["◎"] = shared
        else:
            decorations["✓"] = group["bounds"]
        hidden = [n for n in nodes if n["text"] in ("★", "●", "AL", "◎", "✓")]
        assert all(n["accessibilityHidden"] for n in hidden)
        assert sorted(n["text"] for n in hidden) == sorted(decorations)
        for node in hidden:
            outer, box = decorations[node["text"]], node["bounds"]
            for axis, size in (("x", "width"), ("y", "height")):
                assert box[size] > 0
                assert outer[axis] <= box[axis] <= outer[axis] + outer[size] - box[size]
                if node["text"] == "●":
                    assert box[axis] + box[size] == outer[axis] + outer[size]
            if node["text"] == "✓":
                assert box["x"] + box["width"] <= body["bounds"]["x"]
        button, = [n for n in nodes if n["role"] == "Button"]
        assert button["label"] == "Toggle details"
        assert [n["id"] for n in nodes if n["focused"]] == ([button["id"]] if i else [])


def verify_decorations(steps):
    trees = [step["elements"] for step in steps if step["action"] == "tree"]
    toggle = "Toggle navigation"
    focus = [None, "Bold", "Bold", "Left", "Left", "Right", "Right",
             toggle, toggle, toggle, "Files", "Files", "Files"]
    for i, (nodes, active) in enumerate(zip(trees, focus, strict=True)):
        buttons = [n for n in nodes if n["type"] == "button"]
        controls = {n["label"]: n for n in buttons}
        names = {"Bold", "Left", "Right", toggle}
        icons = {"B": "Bold", "◀": "Left", "▶": "Right", "☰": toggle}
        if i != 8:
            names.add("Files")
            icons.update({"▤": "Files", "⌄": "Files", "◆": "Workspace"})
            assert controls["Files"]["expanded"] is (i == 11)
        if i == 11:
            names.add("Drafts")
        assert controls.keys() == names and len(buttons) == len(names)
        for name, button in controls.items():
            assert not button["accessibilityHidden"]
            assert button["role"] == ("Radio" if name in ("Left", "Right") else "Button")
        assert [n["id"] for n in nodes if n["focused"]] == (
            [controls[active]["id"]] if active else [])
        assert controls["Bold"]["ariaPressed"] is (i >= 2)
        assert controls["Left"]["checked"] is (4 <= i < 6)
        assert controls["Right"]["checked"] is (i >= 6)
        assert not any(n["type"] == "svg" for n in nodes)
        assert sorted(n["text"] for n in nodes if n.get("text") and n["accessibilityHidden"]) == sorted(icons)
        for symbol, name in icons.items():
            icon, = [n for n in nodes if n["text"] == symbol]
            box = icon["bounds"]
            assert box["width"] > 0 and box["height"] > 0
            if name in controls:
                button = controls[name]["bounds"]
                for axis, size in (("x", "width"), ("y", "height")):
                    assert button[axis] <= box[axis] <= button[axis] + button[size] - box[size]
            if name != toggle:
                caption, = [n["bounds"] for n in nodes if n["text"] == name]
                assert abs(caption["y"] - box["y"]) < box["height"]
                if symbol == "⌄":
                    assert caption["x"] + caption["width"] <= box["x"]
                else:
                    assert box["x"] + box["width"] <= caption["x"]


def verify_sort_icons(steps):
    names = ["File", "Owner", "City", "Name"]
    trees = [step["elements"] for step in steps if step["action"] == "tree"]
    focus = [None, 0, 0, 0, 1, 1, 2, 2, 2, 3, 3]
    states = ["----", "----", "↑---", "↓---", "↓---", "-↑--",
              "-↑--", "-↑▲-", "-↑▼-", "-↑▼-", "-↑-▲"]
    for nodes, active, icons in zip(trees, focus, states, strict=True):
        headers = [n for n in nodes if n["role"] == "ColumnHeader"]
        buttons = [n for n in nodes if n["role"] == "Button"]
        for group in (headers, buttons):
            assert [n["label"] for n in group] == names
            assert all(not n["accessibilityHidden"] for n in group)
        assert [n["id"] for n in nodes if n["focused"]] == (
            [] if active is None else [buttons[active]["id"]])
        assert headers[0]["bounds"]["x"] < headers[1]["bounds"]["x"]
        assert headers[2]["bounds"]["x"] > headers[3]["bounds"]["x"]
        assert not any(n["type"] == "svg" for n in nodes)
        marks = [n for n in nodes if n.get("text") in ("↑", "↓", "▲", "▼")]
        assert [n["text"] for n in marks] == list(icons.replace("-", ""))
        for i, icon in enumerate(icons):
            expected = "none" if icon == "-" else "ascending" if icon in "↑▲" else "descending"
            assert headers[i]["ariaSort"] == expected
            if icon == "-":
                continue
            mark, = [n for n in marks if n["text"] == icon]
            caption, = [n for n in nodes if n.get("text") == names[i]]
            box, text, button = (n["bounds"] for n in (mark, caption, buttons[i]))
            assert mark["accessibilityHidden"] and box["width"] > 0 and box["height"] > 0
            for axis, size in (("x", "width"), ("y", "height")):
                assert button[axis] <= box[axis] <= button[axis] + button[size] - box[size]
            if i < 2:
                assert text["x"] + text["width"] <= box["x"]
            else:
                assert box["x"] + box["width"] <= text["x"]


def verify_indicators(steps, commands):
    trees = [step["elements"] for step in steps if step["action"] == "tree"]
    names = ("Notify", "Daily", "Sync", "Managed")
    roles = ("Checkbox", "Radio", "Switch", "Switch")
    states = ("0001", "1001", "1101", "1111", "1111", "0111", "0101")
    focus = (None, "Notify", "Daily", "Sync", None, "Notify", "Sync")
    clicks = [cmd["pointerDown"] for cmd in commands if "pointerDown" in cmd]
    assert clicks == [cmd["pointerUp"] for cmd in commands if "pointerUp" in cmd]
    assert len(clicks) == 3
    for i, (nodes, bits, active) in enumerate(zip(trees, states, focus, strict=True)):
        fields = [node for node in nodes if node["type"] == "input"]
        assert len(fields) == len(names)
        assert [node["label"] for node in nodes if node["focused"]] == ([active] if active else [])
        assert not any(node["type"] == "svg" for node in nodes), "Default art still mounted"
        hidden = [n for n in nodes if n["accessibilityHidden"] and not n["text"]]
        assert len(hidden) == 4 and all(n["type"] == "div" for n in hidden)
        labels = [node for node in nodes if node["type"] == "label"]
        assert len(labels) == len(names)
        marks = ("+" if bits[0] == "1" else None, "D" if bits[1] == "1" else None,
                 "On" if bits[2] == "1" else "Off", "On")
        for field, name, role, bit, mark in zip(fields, names, roles, bits, marks, strict=True):
            assert (field["label"], field["role"]) == (name, role)
            assert field["disabled"] is (name == "Managed") and field["checked"] is (bit == "1")
            assert field["elementId"] and not field["accessibilityHidden"]
            label, = [n for n in labels if n["labelFor"] == field["elementId"]]
            assert label["label"] == name and not label["accessibilityHidden"]
            box = field["bounds"]
            x, y = box["x"], box["y"]
            right, bottom = x + box["width"], y + box["height"]
            content = [n for n in nodes if n["text"] and y <= n["bounds"]["y"] < bottom
                       and x <= n["bounds"]["x"] < right]
            assert [n["text"] for n in content] == ([mark] if mark else [])
            for item in content:
                rect = item["bounds"]
                assert item["accessibilityHidden"]
                assert rect["width"] > 0 and rect["height"] > 0
                assert rect["x"] + rect["width"] <= right and rect["y"] + rect["height"] <= bottom
            if 3 <= i <= 5 and name == ("Managed", "Notify", "Sync")[i - 3]:
                px, py = clicks[i - 3]
                assert x <= px < right and y <= py < bottom


def verify_triggers(steps, commands, disabled_clicks):
    names = ["Confirm", "Commands", "Details", "Tour", "Dismiss"]
    disabled = ["Disabled " + name.lower() for name in names]
    frames = [s["elements"] for s in steps if s["action"] == "tree"]
    assert len(frames) == (6 if disabled_clicks else 11)
    for i, nodes in enumerate(frames):
        count = 0 if disabled_clicks else i
        focus = [names[(count - 1) % len(names)]] if count else []
        assert [n["label"] for n in nodes if n["focused"]] == focus
        assert any(n["label"] == "Actions " + "DMPGTDMPGT"[:count] + "." for n in nodes)
        buttons = [n for n in nodes if n["role"] == "Button"]
        assert sorted(n["label"] for n in buttons) == sorted(names + disabled)
        for button in buttons:
            label = button["label"]
            off = label in disabled
            index = (disabled if off else names).index(label)
            assert button["disabled"] is off and button["hasPopup"] is (index == 1), label
            expanded = None if index in (0, 4) else not off and index < count <= index + 5
            assert button["expanded"] is expanded, (i, label)
            if disabled_clicks and off and index == i:
                x, y = commands[3 * i + 1]["clickAt"]
                box = button["layoutBounds"]
                assert box["x"] <= x < box["x"] + box["width"], label
                assert box["y"] <= y < box["y"] + box["height"], label


def verify_paired_overflow(steps):
    frames = [s["elements"] for s in steps if s["action"] == "tree"]
    assert len(frames) == 5
    for i, nodes in enumerate(frames):
        for prefix, visible, offset in [("Top", ["AB", "BA", "BA", "B", "BA"], 0),
                                        ("Base", ["CD", "CD", "CD", "D", "CD"], 12)]:
            buttons = [n for n in nodes if n["role"] == "Button" and (n["label"] or "").startswith(prefix + " ")]
            buttons.sort(key=lambda n: n["layoutBounds"]["x"])
            expected = visible[i] + str(4 - len(visible[i]))
            assert [n["label"] for n in buttons] == [prefix + " " + item for item in expected]
            for j, button in enumerate(buttons):
                box = button["layoutBounds"]
                assert box["width"] == 96 and box["x"] == offset + 96 * j, (i, button["label"])
            if prefix == "Base":
                first = buttons[0]["layoutBounds"]
                center = first["y"] + first["height"] / 2
                rules = [n["layoutBounds"] for n in nodes if n["layoutBounds"]["width"] == 12]
                assert rules and all(b["x"] == 0 and b["height"] == 20 and b["y"] + 10 == center for b in rules)


def verify_tree_reset(steps):
    """The nested root owns a separate checked set despite using the same branch key."""
    frames = [s["elements"] for s in steps if s["action"] == "tree"]
    histories = ["", "", "-IO", "-IO+", "-IO+O"]
    for i, (nodes, history) in enumerate(zip(frames, histories, strict=True)):
        assert sorted(n["label"] for n in nodes if n["role"] == "Tree") == ["Library", "Local"]
        assert any(n["label"] == f"History {history}." for n in nodes)
        focus = [] if i == 0 else ["Private" if i == 1 else "Shared Local"]
        assert [n["label"] for n in nodes if n["focused"]] == focus
        checked = {"Shared": i in (2, 3), "Private": i >= 2, "Downloads": False, "Recent": False}
        items = [n for n in nodes if n["role"] == "TreeItem"]
        boxes = [n for n in nodes if n["role"] == "Checkbox"]
        assert len(items) == len(boxes) == len(checked)
        assert {n["label"]: n["checked"] for n in boxes} == checked
        assert {n["label"]: n["expanded"] for n in items} == {
            "Shared Local": i != 2, "Private": False, "Downloads": None, "Recent": None,
        }
        for item in items:
            assert item["level"] == 1
            assert item["checked"] is checked[item["label"].removesuffix(" Local")]


def verify_workspaces(steps):
    """Equal category IDs must not couple controlled and uncontrolled navs."""
    frames = [s["elements"] for s in steps if s["action"] == "tree"]
    focus = [None, "Team files", "Personal files", "Personal drafts", "Personal files",
             "Apply", "Team home", "Personal files", "Personal home"]
    for i, (nodes, target) in enumerate(zip(frames, focus, strict=True)):
        assert [n["label"] for n in nodes if n["focused"]] == ([] if target is None else [target])
        buttons = [n for n in nodes if n["role"] == "Button"]
        expected = {"Apply": (None, None)}
        for name, opened, draft in (("Personal", i in (2, 3, 7, 8), 3 <= i <= 7),
                                    ("Team", i >= 5, True)):
            expected[name + " home"] = ("false" if draft else "page", None)
            expected[name + " files"] = ("page" if draft and not opened else "false", opened)
            if opened:
                expected[name + " drafts"] = ("page" if draft else "false", None)
        actual = {n["label"]: (n["current"], n["expanded"]) for n in buttons}
        assert len(buttons) == len(expected) and actual == expected, (i, actual, expected)


def verify_portal_notices(steps):
    """Moving a portal must not replace its logical announcement scope."""
    positions = []
    for step in steps:
        if step["action"] != "tree":
            continue
        buttons = [node for node in step["elements"] if node["role"] == "Button"]
        assert sorted(node["label"] for node in buttons) == ["Local", "Move", "Send"]
        y = {node["label"]: node["layoutBounds"]["y"] for node in buttons}
        positions.append(y["Send"] - y["Local"])
    before, moved, restored = positions
    assert before < 0 < moved and before == restored, positions

    # The source batches Export. The destination delivers Inbox immediately.
    def batch(sequence):
        return dict(sequence=sequence, text="Export. ", assertive=True)

    local = dict(sequence=2, text="Inbox", assertive=False)
    actual = [s["announcement"] for s in steps if s["action"] == "announcement"]
    assert actual == [None, batch(1), batch(1), local, local, batch(3), batch(3), batch(4)], actual


def report(out, jobs, cases, names):
    rows = []
    for name in sorted(names):
        sources = {}
        for job in jobs:
            if name in job["components"]:
                sources.setdefault(job["source"], []).append(job.get("caseId", job["source"]))
        passed = [s for s, keys in sources.items() if all(cases.get(k, {}).get("ok") for k in keys)]
        rows.append(["R" + name, " | ".join(passed), " | ".join(sources)])
    with (out / "coverage.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["Component", "Passing template references", "All template references"])
        writer.writerows(rows)
    return sum(bool(row[1]) for row in rows)


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cli", type=Path)
    parser.add_argument("renderer", type=Path)
    parser.add_argument("--additional-scenarios", action="store_true",
                        help="Run the matching Name.json for each extra src/Name.rv instead of the startup sweep")
    args = parser.parse_args()
    cli, renderer = args.cli.resolve(strict=True), args.renderer
    subprocess.run(["git", "check-ignore", "-q", "target/rust/tmp/probe"], check=True)
    subprocess.run([sys.executable, "tools/catalog.py", "--check"], check=True)
    scratch = Path("target/rust").resolve()
    scratch.mkdir(parents=True, exist_ok=True)
    out = Path(tempfile.mkdtemp(dir=scratch, prefix="example-windows-"))
    print(out, flush=True)
    env = dict(os.environ, CARGO_INCREMENTAL="0")
    for key, folder in {"TEMP": "tmp", "TMP": "tmp", "TMPDIR": "tmp", "RUVUE_CACHE_DIR": "cache",
                        "CARGO_TARGET_DIR": "out", "CARGO_BUILD_BUILD_DIR": "build", "CARGO_HOME": "cargo"}.items():
        target = Path(env.get(key) or scratch / folder).resolve()
        if not target.is_relative_to(scratch.parent):
            target = scratch / folder
        target.mkdir(parents=True, exist_ok=True)
        env[key] = str(target)
    env = ruvis_pin.environment(renderer, env)
    probe = out / "probe.json"
    write(probe, [{"advanceMs": 32}, {"tree": True}] * 2)
    catalog = read(Path("docs/catalog.json"))
    jobs = list(plan(catalog))
    assert jobs and len(jobs) == len({job["source"] for job in jobs})
    scope = catalog["publicEntries"]
    if args.additional_scenarios:
        jobs = list(additional_scenarios(jobs))
        if not jobs:
            raise SystemExit("No additional scenarios found")
        scope = {name for job in jobs for name in job["components"]}
    cli_hash = digest(cli)
    for job in jobs:
        job["scenarioHash"] = digest(Path(job["scenario"]) if job["scenario"] else probe)
    revision = ruvis_pin.check_renderer(renderer)["revision"]
    write(out / "plan.json", dict(cli=cli_hash, renderer=str(renderer), revision=revision, jobs=jobs,
                                  mode="additional-scenarios" if args.additional_scenarios else "windows"))
    cases = {}
    for index, job in enumerate(jobs, 1):
        source = job["source"]
        assert digest(cli) == cli_hash and digest(Path(source)) == job["sha256"]
        path = Path(job["scenario"]) if job["scenario"] else probe
        check_inputs(job, path)
        scenario_hash = job["scenarioHash"]
        commands = read(path)
        result = subprocess.run([cli, "test", "-p", job["package"], source, "--scenario", path,
                                 "--engine", "native", *ruvis_pin.renderer_args(renderer), "--json"],
                                capture_output=True, env=env)
        stem = f"{index:04d}-{job['package']}-{Path(source).stem}"
        trace = out / (stem + ".json")
        trace.write_bytes(result.stdout)
        (out / (stem + ".log")).write_bytes(result.stderr)
        case = dict(trace=trace.name, sha256=digest(trace), exit=result.returncode,
                    scenarioHash=scenario_hash, ok=False)
        key = job.get("caseId", source)
        assert key not in cases, key
        cases[key] = case
        try:
            result.check_returncode()
            check_inputs(job, path)
            assert digest(Path(source)) == job["sha256"]
            data = read(trace)
            verify(job, commands, data)
            ruvis_pin.record_hosts(data, renderer, env, out / (stem + ".pin.json"), trace)
            case.update(ok=True, steps=len(commands))
        except (AssertionError, subprocess.CalledProcessError, KeyError, ValueError, TypeError) as exc:
            case["error"] = repr(exc)
        print(index, len(jobs), source, case["ok"], flush=True)
        write(out / "cases.json", cases)
    assert ruvis_pin.check_renderer(renderer)["revision"] == revision
    assert digest(cli) == cli_hash
    count = report(out, jobs, cases, scope)
    failed = [key for key, case in cases.items() if not case["ok"]]
    print("Failed windows", len(failed), "Passing template references", count, "of", len(scope))
    return int(bool(failed) or count != len(scope))


if __name__ == "__main__":
    sys.exit(main())
