"""Replay Fluent Input and Textarea edits and compare every editor with stable Chrome frames."""
import json
import math
import sys
from pathlib import Path

from PIL import Image, ImageChops
import preview
from evidence import digest


def editor_differences(mask, rows, scale):
    """Report inner paint differences separately without excluding them from the frame gate."""
    result = {}
    for row in rows:
        rect = row["editor"]
        edges = []
        for axis, extent in (("x", "width"), ("y", "height")):
            edges.append((math.ceil((rect[axis] + 2) * scale),
                          math.floor((rect[axis] + rect[extent] - 2) * scale)))
        (left, right), (top, bottom) = edges
        patch = mask.crop((left, top, right, bottom))
        result[row["label"]] = patch.width * patch.height - patch.histogram()[0]
    return result


def verify(kind):
    cli, renderer, engine = sys.argv[1:]
    assert kind in ("textarea", "input")
    multiline = kind == "textarea"
    web = Path("target") / f"{kind}-web"
    reference = json.loads((web / "reference.json").read_bytes())
    assert reference["version"] == "9.75.0"
    root = Path("target") / kind / engine
    root.mkdir(exist_ok=True, parents=True)
    issues = []
    inputs = [Path(f"examples/{kind}") / name for name in
              ("App.ruvue", "Fields.ruvue", "Association.ruvue", "association.json")]
    inputs += [Path(f"tools/reference/{kind}.{ext}") for ext in ("cjs", "jsx")]
    inputs += [Path(__file__), Path("tools/reference/stable.cjs"), Path("tools/reference/package-lock.json")]
    components = Path("crates/rufluent/components")
    inputs += [components / name for name in ("RTheme.ruvue", "forms/RField.ruvue", "forms/RLabel.ruvue")]
    inputs += ([components / "forms/RTextarea.ruvue"] if multiline else
               [components / "RInput.ruvue", components / "RFieldSurface.ruvue"])
    sources = {p.relative_to(Path.cwd()).as_posix() if p.is_absolute() else p.as_posix(): digest(p) for p in inputs}
    report = dict(engine=engine, sources=sources, cli=digest(Path(cli)), reference=digest(web / "reference.json"),
                  cases={}, issues=issues)
    for key, cases in reference["cases"].items():
        theme, scale = key.split("-")
        steps = []
        captures = {}
        def record(action):
            png = root / f"{key}-{action}.png"
            steps.append({"screenshot": png.resolve().as_posix()})
            captures[action] = (png, len(steps))
            steps.extend({"inspect": row["label"]} for row in cases[0]["rows"])

        record("rest")
        steps.append({"key": "Tab"})
        record("focus")
        if multiline:
            steps.extend([{"type": "A"}, {"key": "Enter"}, {"type": "B"}])
            record("multiline")
        else:
            steps.extend([{"type": "A"}, {"type": "B"}, {"key": "Enter"}])
            record("edit")
            steps.append({"key": "Control+z"})
            record("undo")
            steps.append({"key": "Control+y"})
            record("redo")
        steps.extend([{"key": "Tab"}] * 3 + [{"type": "x"}])
        record("readonly")
        steps.extend([{"key": "Tab"}, {"assertFocused": "Invalid"}] + [{"key": "Tab"}] * (4 if multiline else 7)
                     + [{"key": "End"}, {"type": "x"}])
        record("reject")
        scenario = root / f"{key}-steps.json"
        scenario.write_bytes(json.dumps(steps).encode())
        result = preview.run([cli, "test", f"examples/{kind}/App.ruvue", "--backend", "ruvis",
                              "--ruvis-path", renderer, "--theme", theme, "--scale", scale,
                              "--engine", engine, "--json", "--scenario", str(scenario)],
                             capture_output=True, encoding="utf8", timeout=150)
        (root / f"{key}.json").write_bytes(result.stdout.encode())
        data = json.loads(result.stdout)
        assert data["ok"] and data["engine"] == engine and len(data["steps"]) == len(steps), data["diagnostics"]
        edits = [e["args"][0] for e in data["events"] if e["name"] == "update:modelValue"]
        if edits != cases[-1]["edits"]:
            issues.append([key, "events", "update:modelValue", edits, cases[-1]["edits"]])
        assert [e["args"] for e in data["events"] if e["name"] == "rejected"] == [[cases[-1]["edits"][-1]]]
        tree = preview.run([cli, "tree", f"examples/{kind}/App.ruvue", "--backend", "ruvis",
                            "--ruvis-path", renderer, "--theme", theme, "--scale", scale,
                            "--engine", engine, "--json"], capture_output=True, encoding="utf8", timeout=150)
        (root / f"{key}-tree.json").write_bytes(tree.stdout.encode())
        layout = json.loads(tree.stdout)
        assert layout["ok"] and layout["engine"] == engine
        editors = [node for node in layout["elements"] if node["type"] == kind]
        assert [node["label"] for node in editors] == [row["label"] for row in cases[0]["rows"]]
        if not multiline:
            slots = [node for node in layout["elements"] if node["type"] == "text"]
            assert [node["label"] for node in slots] == ["$", "USD", "Find", "kg"]
            expected_slots = [row[side] for row in cases[0]["rows"] for side in ("before", "after") if row[side]]
            assert len(slots) == len(expected_slots)
            for node, box in zip(slots, expected_slots):
                if node["layoutBounds"] != box:
                    issues.append([key, "rest", node["label"], "slot", node["layoutBounds"], box])
        frames = report["cases"][key] = {}
        assert list(captures) == [case["action"] for case in cases]
        assert all(len(case["rows"]) == (10 if multiline else 13) for case in cases)
        for case in cases:
            action = case["action"]
            png, first = captures[action]
            expected = web / png.name
            assert len(case["hashes"]) == 5 and set(case["hashes"]) == {digest(expected)}
            for index, row in enumerate(case["rows"]):
                item = data["steps"][first + index]
                sem = item["semantics"]
                checks = {prop: row[prop] for prop in ("value", "readOnly", "disabled", "placeholder", "required", "invalid")}
                checks.update(role="TextInput", name=row["label"], focused=row["focus"], multiline=multiline, accessibilityHidden=False)
                for prop, value in checks.items():
                    if sem[prop] != value:
                        issues.append([key, action, row["label"], prop, sem[prop], value])
                for prop in ("fontSize", "lineHeight"):
                    if item["style"][prop] != float(row[prop].removesuffix("px")):
                        issues.append([key, action, row["label"], prop, item["style"][prop], row[prop]])
                layout_box = item["layoutBounds"]
                if action == "rest" and editors[index]["layoutBounds"] != layout_box:
                    issues.append([key, action, row["label"], "tree", editors[index]["layoutBounds"], layout_box])
                if layout_box != row["editor"]:
                    issues.append([key, action, row["label"], "layout", layout_box, row["editor"]])
                if item["bounds"] != editors[index]["bounds"]:
                    issues.append([key, action, row["label"], "paint", item["bounds"], editors[index]["bounds"]])
            a, b = (Image.open(p).convert("RGB") for p in (png, expected))
            assert a.size == b.size
            diff = ImageChops.difference(a, b)
            red, green, blue = diff.split()
            mask = ImageChops.lighter(ImageChops.lighter(red, green), blue)
            changed = a.width * a.height - mask.histogram()[0]
            frames[action] = dict(sha256=digest(png), changed=changed, bounds=diff.getbbox(),
                                  editorPixels=editor_differences(mask, case["rows"], int(scale)))
            if changed:
                issues.append([key, action, "pixels", changed])
        association = Path(f"examples/{kind}/association.json")
        result = preview.run([cli, "test", f"examples/{kind}/Association.ruvue", "--backend", "ruvis",
                              "--ruvis-path", renderer, "--theme", theme, "--scale", scale,
                              "--engine", engine, "--json", "--scenario", str(association)],
                             capture_output=True, encoding="utf8", timeout=150)
        (root / f"{key}-association.json").write_bytes(result.stdout.encode())
        linked = json.loads(result.stdout)
        assert linked["ok"] and linked["engine"] == engine and len(linked["steps"]) == 6, linked["diagnostics"]
        identifiers = set()
        for i, label, text, size, required in (
                (2, "Summary", ("Enter a summary Use two lines No links" if multiline else "Enter a summary Use plain text No links"), 12, True),
                (5, "Comments", "Optional", 16, False)):
            item = linked["steps"][i]
            sem = item["semantics"]
            assert sem["name"] == label and sem["role"] == "TextInput" and sem["focused"] and sem["multiline"] == multiline
            assert sem["required"] == sem["invalid"] == required and sem["description"] == text
            assert item["style"]["fontSize"] == size and sem["elementId"]
            ids = sem["describedBy"].split()
            assert len(ids) == (3 if required else 1)
            if required:
                assert ids[-1] == "extra"
            assert identifiers.isdisjoint([sem["elementId"], *ids])
            identifiers.update([sem["elementId"], *ids])
        print(key, len(steps), len(linked["steps"]), len(issues), flush=True)
    assert set(report["cases"]) == {"light-1", "light-2", "dark-1", "dark-2"}
    (root / "report.json").write_bytes(json.dumps(report, indent=2).encode())
    if issues:
        raise SystemExit(f"{len(issues)} differences, see {root / 'report.json'}")
