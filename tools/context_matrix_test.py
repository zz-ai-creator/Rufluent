import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from context_matrix import box_matches, combine, digest, measure, provider_pairs, raw_names, read_reference, scenario, themed_source, with_theme
from rating_context import inspect as inspect_rating


class ContextMatrixTest(unittest.TestCase):
    def test_provider_pairs_keep_document_light_and_nested_direction(self):
        jobs = [dict(id=f"{theme}-{scale}", scale=scale, scenario=f"{theme}/{scale}")
                for theme in ("light", "dark") for scale in (1, 2)]
        Path("target").mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir="target") as folder:
            source = Path(folder) / "src/App.rv"
            source.parent.mkdir()
            source.write_bytes(b'<RFluentProvider><RFluentProvider dir="rtl"/></RFluentProvider>')

            def capture(pair, name, entry):
                value = {"light-matrix": "webLight", "dark-matrix": "webDark"}[name]
                self.assertEqual(Path(entry).read_text(),
                                 f'<RFluentProvider theme="{value}"><RFluentProvider dir="rtl"/></RFluentProvider>')
                self.assertEqual([job["theme"] for job in pair], ["light", "light"])
                return [job["scenario"] for job in pair]

            rows = list(provider_pairs(jobs, source, capture))
            self.assertEqual([(row["id"], action) for row, action in rows],
                             [(job["id"], job["scenario"]) for job in jobs])
            with self.assertRaises(ValueError):
                list(provider_pairs(jobs[:-1], source, capture))
            with self.assertRaises(ValueError):
                list(provider_pairs(jobs, source, lambda *args: [1]))

    def test_tall_context_keeps_bottom_of_viewport(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            image = Image.new("RGB", (580, 420), "white")
            web, native = path / "old.png", path / "new.png"
            image.save(web)
            image.putpixel((500, 419), (0, 0, 0))
            image.save(native)
            with self.assertRaises(AssertionError):
                measure(web, native, path, 1, [])
            diff = measure(web, native, path, 1, [], height=420)["viewport"]
            self.assertEqual(diff.size, (580, 420))
            self.assertEqual(sum(diff.histogram()[9:]), 1)

    def test_id_suffix_stability_is_per_case(self):
        from identity_context import Identity
        inspect = Identity()
        errors = []

        def check(name, actual, expected):
            if actual != expected:
                errors.append(name)

        def sample(index, prefix, suffix):
            ref = prefix + "field-caption"
            box = dict(label="First", htmlFor="control", id="control", labelId=ref)
            state = dict(count=7, boxes=[box] + [dict(label=str(i)) for i in range(6)])
            node = dict(label="First", labelledBy=ref, elementId=prefix + "field-" + suffix, role="TextInput")
            inspect(index, state, [dict(elementId=ref), node], [node], check)

        sample(0, "outer-", "one")
        sample(1, "nested-", "one")
        sample(2, "outer-", "two")
        sample(0, "outer-", "two")
        self.assertEqual(errors, ["First stable"])

    def test_portal_checks_mount_and_history_even_when_geometry_matches(self):
        from portal import inspect
        errors = []

        def check(name, actual, expected):
            if actual != expected:
                errors.append(name)

        state = dict(history="History S.", target="alt", boxes=[dict(label="Open report"), dict(label="history")])
        nodes = [dict(elementId="history", text="History D."), dict(elementId="alt", layoutBounds={"y": 20})]
        controls = [dict(label="Open report", layoutBounds={"y": 42})]
        targets = inspect(0, state, nodes, controls, check)
        self.assertEqual(targets, {0: dict(control_name="Open report"), 1: dict(element_id="history")})
        self.assertEqual(errors, ["destination", "history"])

    def test_structural_selector_does_not_fall_back_to_text_or_template(self):
        decoy = dict(elementId="child", text="Projects", label="Projects", template=6)
        row = dict(elementId="projects-row", text="", label="", template=134)
        box = dict(label="Projects", element_id="projects-row")
        for panel in (False, True):
            for rows in ([], [row], [row, row.copy()]):
                self.assertEqual(box_matches(box, [decoy, *rows], [decoy], panel), rows)
        avatar = dict(label="Ada Lovelace")
        self.assertEqual(box_matches(dict(label="AL", control_name="Ada Lovelace"),
                                     [avatar], [avatar], True), [avatar])

    def test_star_ids_are_independent_of_radio_order_and_state(self):
        def radio(label, pos):
            return dict(role="Radio", template=pos, label=label, disabled=False, checked=label == "1")

        state = dict(counts=[3, 3], boxes=[dict(label=s) for s in ["Change mode", *([""] * 6), "After"]],
                     ax=[dict(role="radio", name=s, attrs={"checked": str(s == "1").lower()}) for s in ("1", "2")])
        errors = []

        def check(name, actual, expected):
            if actual != expected:
                errors.append(name)

        controls = [radio("2", 250), radio("1", 190)]
        targets = inspect_rating(1, state, [], controls, check)
        self.assertEqual([targets[i]["element_id"] for i in range(1, 7)],
                         ["display-1", "display-2", "display-3", "edit-1", "edit-2", "edit-3"])
        self.assertEqual(errors, [])
        controls[0].update(template=150, checked=True)
        inspect_rating(2, state, [], controls, check)
        self.assertEqual(errors, ["radio order", "2 checked"])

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

    def test_theme_preserves_nested_direction_provider(self):
        root = b'<RFluentProvider class="page">'
        inner = b'<RFluentProvider :dir="dir">Body</RFluentProvider>'
        template = root + inner + b'</RFluentProvider>'
        themed = with_theme(template, "dark", root=root)
        self.assertEqual(themed, b'<RFluentProvider class="page" theme="webDark">' +
                         inner + b'</RFluentProvider>')
        with self.assertRaises(ValueError):
            with_theme(themed, "light", root=themed.split(b">", 1)[0] + b">")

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
