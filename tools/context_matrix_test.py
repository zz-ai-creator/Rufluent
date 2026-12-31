import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from context_matrix import combine, digest, measure, raw_names, read_reference, scenario, themed_source, with_theme


class ContextMatrixTest(unittest.TestCase):
    def test_structural_rows_score_the_inner_edge_at_both_scales(self):
        Path("target").mkdir(exist_ok=True)
        for scale in (1, 2):
            with tempfile.TemporaryDirectory(dir="target") as folder:
                path = Path(folder)
                image = Image.new("RGB", (580 * scale, 360 * scale), "white")
                web, native = path / "web.png", path / "native.png"
                image.save(web)
                for y in (19, 20, 30, 31):
                    image.putpixel((14 * scale, y * scale), (0, 0, 0))
                image.save(native)
                boxes = [dict(label="Header", x=10, y=10, width=20, height=10, rule="bottom"),
                         dict(label="Footer", x=10, y=30, width=20, height=10, rule="top")]
                areas = measure(web, native, path, scale, boxes)
                for label in ("Header", "Footer"):
                    rule = areas[label + " rule"]
                    self.assertEqual(rule.size, (20 * scale, scale))
                    self.assertEqual(sum(rule.histogram()[9:]), 1)
                    self.assertEqual(sum(areas[label + " +4px"].histogram()[9:]), 2)
                self.assertEqual(sum(areas["viewport"].histogram()[9:]), 4)

    def test_record_whitespace_even_when_normalized_names_match(self):
        controls = [dict(role="Group", label="Pending")]
        ax = [dict(role="group", name="Pending ")]
        actual, expected = raw_names(controls, {"Group": "group"}, ax)
        self.assertEqual(actual, [("group", "Pending")])
        self.assertEqual(expected, [("group", "Pending ")])

    def test_combined_report_keeps_failures_and_rejects_rescores(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            issue = ["light-2", 1, "focus", [], ["Work"]]
            runs = [path / "light", path / "dark"]
            for root in runs:
                root.mkdir()
                data = dict(cli="same", providerTheme=root.name, issues=[issue] if root.name == "light" else [],
                            cases={root.name + "-" + str(scale): {} for scale in (1, 2)})
                (root / "report.json").write_text(json.dumps(data))
                for name in ("trace.json", "ruvis-pin.json"):
                    (root / name).write_text("{}")
            self.assertEqual(combine(path, runs)["issues"], [issue])
            (runs[1] / "report.json").write_text(json.dumps(dict(data, rechecked="other")))
            with self.assertRaises(AssertionError):
                combine(path, runs)

    def test_preserve_keyboard_pointer_and_settling_interval(self):
        actions = ["start", "Tab", [23, 45], "pick"]
        for delay in (64, 350):
            steps = scenario(actions, Path("shots"), "dark-2", delay)
            self.assertEqual([s["advanceMs"] for s in steps if "advanceMs" in s], [delay] * 4)
            self.assertEqual([s for s in steps if "advanceMs" not in s and "tree" not in s and "screenshot" not in s],
                             [{"key": "Tab"}, {"pointerMove": [23, 45]}, {"pointerDown": [23, 45]},
                              {"pointerUp": [23, 45]}])
            self.assertEqual(steps[-1], {"screenshot": "shots/dark-2-3.png"})
        with self.assertRaises(AssertionError):
            scenario(["start", "pick"], Path("shots"), "light-1", 350)

    def test_theme_changes_only_provider(self):
        template = b"<window>\r\n<RFluentProvider>Content</RFluentProvider></window>"
        for theme, value in (("light", b"webLight"), ("dark", b"webDark")):
            attr = b' theme="' + value + b'"'
            data = with_theme(template, theme)
            self.assertEqual(data.count(attr), 1)
            self.assertEqual(data.replace(attr, b""), template)
        for invalid in (template * 2, b"<window/>"):
            with self.assertRaises(ValueError):
                with_theme(invalid, "dark")

    def test_themed_entry_preserves_siblings_and_rejects_stale_files(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "src/Choices.rv"
            source.parent.mkdir()
            template = b"<RFluentProvider><Section/></RFluentProvider>"
            source.write_bytes(template)
            sibling = source.with_name("Section.rv")
            sibling.write_bytes(b"<div/>")
            light = Path(themed_source(source, "light", [sibling.name]))
            dark = Path(themed_source(source, "dark", [sibling.name]))
            self.assertNotEqual(light, dark)
            self.assertEqual(source.read_bytes(), template)
            self.assertEqual(light.read_bytes(), with_theme(template, "light"))
            self.assertEqual(dark.with_name(sibling.name).read_bytes(), sibling.read_bytes())
            light.write_bytes(b"stale")
            with self.assertRaises(ValueError):
                themed_source(source, "light", [sibling.name])
            sibling.write_bytes(b"<button/>")
            self.assertNotEqual(light, Path(themed_source(source, "light", [sibling.name])))

    def test_five_frames_and_both_margins(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            web, native = path / "dark-1-0.png", path / "native.png"
            image = Image.new("RGB", (580, 360), "white")
            image.save(web)
            image.putpixel((6, 10), (0, 0, 0))
            image.save(native)
            record = dict(raster="serial", version="9.75.0", states=[dict(hashes=[digest(web)] * 5)])
            meta = path / "dark-1.json"
            meta.write_text(json.dumps(record))
            read_reference(path, "dark-1", 1)
            record["states"][0]["hashes"][-1] = digest(native)
            meta.write_text(json.dumps(record))
            with self.assertRaises(AssertionError):
                read_reference(path, "dark-1", 1)
            boxes = [dict(label="Work", x=10, y=10, width=20, height=20)]
            areas = measure(web, native, path, 1, boxes)
            self.assertEqual({k: sum(v.histogram()[9:]) for k, v in areas.items()},
                             {"viewport": 1, "Work": 0, "Work +4px": 1})
