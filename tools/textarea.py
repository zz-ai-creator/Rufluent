"""Replay Fluent Textarea edits and compare every editor with stable Chrome frames."""
import json
import sys
from pathlib import Path

from PIL import Image, ImageChops
import preview
from evidence import digest

cli, renderer, engine = sys.argv[1:]
web = Path("target/textarea-web")
reference = json.loads((web / "reference.json").read_bytes())
assert reference["version"] == "9.75.0"
root = Path("target/textarea") / engine
root.mkdir(exist_ok=True, parents=True)
issues = []
report = dict(engine=engine, cli=digest(Path(cli)), reference=digest(web / "reference.json"),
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
    steps.extend([{"type": "A"}, {"key": "Enter"}, {"type": "B"}])
    record("multiline")
    steps.extend([{"key": "Tab"}] * 3 + [{"type": "x"}])
    record("readonly")
    steps.extend([{"key": "Tab"}, {"assertFocused": "Invalid"}] + [{"key": "Tab"}] * 4
                 + [{"key": "End"}, {"type": "x"}])
    record("reject")
    scenario = root / f"{key}-steps.json"
    scenario.write_bytes(json.dumps(steps).encode())
    result = preview.run([cli, "test", "examples/textarea/App.ruvue", "--backend", "ruvis",
                          "--ruvis-path", renderer, "--theme", theme, "--scale", scale,
                          "--engine", engine, "--json", "--scenario", str(scenario)],
                         capture_output=True, encoding="utf8", timeout=150)
    (root / f"{key}.json").write_bytes(result.stdout.encode())
    data = json.loads(result.stdout)
    assert data["ok"] and data["engine"] == engine and len(data["steps"]) == len(steps), data["diagnostics"]
    assert [e["args"][0] for e in data["events"] if e["name"] == "update:modelValue"] == cases[-1]["edits"]
    assert [e["args"] for e in data["events"] if e["name"] == "rejected"] == [[cases[-1]["edits"][-1]]]
    frames = report["cases"][key] = {}
    assert list(captures) == [case["action"] for case in cases]
    for case in cases:
        action = case["action"]
        png, first = captures[action]
        expected = web / png.name
        assert len(case["hashes"]) == 5 and set(case["hashes"]) == {digest(expected)}
        for index, row in enumerate(case["rows"]):
            item = data["steps"][first + index]
            sem = item["semantics"]
            checks = {prop: row[prop] for prop in ("value", "readOnly", "disabled", "placeholder", "required", "invalid")}
            checks.update(role="TextInput", name=row["label"], focused=row["focus"], multiline=True, accessibilityHidden=False)
            for prop, value in checks.items():
                if sem[prop] != value:
                    issues.append([key, action, row["label"], prop, sem[prop], value])
            for prop in ("fontSize", "lineHeight"):
                if item["style"][prop] != float(row[prop].removesuffix("px")):
                    issues.append([key, action, row["label"], prop, item["style"][prop], row[prop]])
            if item["bounds"] != row["editor"]:
                issues.append([key, action, row["label"], "box", item["bounds"], row["editor"]])
        a, b = (Image.open(p).convert("RGB") for p in (png, expected))
        assert a.size == b.size
        diff = ImageChops.difference(a, b)
        red, green, blue = diff.split()
        mask = ImageChops.lighter(ImageChops.lighter(red, green), blue)
        changed = a.width * a.height - mask.histogram()[0]
        frames[action] = dict(sha256=digest(png), changed=changed, bounds=diff.getbbox())
        if changed:
            issues.append([key, action, "pixels", changed])
    association = Path("examples/textarea/association.json")
    result = preview.run([cli, "test", "examples/textarea/Association.ruvue", "--backend", "ruvis",
                          "--ruvis-path", renderer, "--theme", theme, "--scale", scale,
                          "--engine", engine, "--json", "--scenario", str(association)],
                         capture_output=True, encoding="utf8", timeout=150)
    (root / f"{key}-association.json").write_bytes(result.stdout.encode())
    linked = json.loads(result.stdout)
    assert linked["ok"] and linked["engine"] == engine and len(linked["steps"]) == 6, linked["diagnostics"]
    identifiers = set()
    for i, label, text, size, required in (
            (2, "Summary", "Enter a summary Use two lines No links", 12, True),
            (5, "Comments", "Optional", 16, False)):
        item = linked["steps"][i]
        sem = item["semantics"]
        assert sem["name"] == label and sem["role"] == "TextInput" and sem["focused"] and sem["multiline"]
        assert sem["required"] == sem["invalid"] == required and sem["description"] == text
        assert item["style"]["fontSize"] == size and sem["elementId"]
        ids = sem["describedBy"].split()
        assert len(ids) == (3 if required else 1)
        if required:
            assert ids[-1] == "extra"
        assert identifiers.isdisjoint([sem["elementId"], *ids])
        identifiers.update([sem["elementId"], *ids])
    print(key, len(steps), len(issues), flush=True)
assert len(report["cases"]) == 4
(root / "report.json").write_bytes(json.dumps(report, indent=2).encode())
if issues:
    raise SystemExit(f"{len(issues)} differences, see {root / 'report.json'}")
