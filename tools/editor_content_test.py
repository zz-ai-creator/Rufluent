import unittest

from PIL import Image

from editor_content import NAMES, check_state, content_layout, parts, pixel_parts
from editor_content_reference import KINDS, SIZES, check_content_geometry
from editor_focus_audit import audit_frame, compare_rest
from editor_search_audit import check_tree
from gallery_pixels import regions
from theme_regions import exact_pixels


class EditorContentTest(unittest.TestCase):
    def test_controlled_clear_keeps_focus_identity_and_other_values(self):
        target = "medium-customSearch"
        fields = [dict(type="input", id=i, label=name, focused=name == target,
                       role="SearchBox", selection={"display": ""}, value="" if name == target else "125")
                  for i, name in enumerate(sorted(NAMES))]
        ids = check_tree(fields, target, "", {})
        active = next(node for node in fields if node["focused"])
        other = next(node for node in fields if not node["focused"])
        for node, key, replacement in [(active, "focused", False), (other, "focused", True),
                                       (other, "value", ""), (active, "id", 99),
                                       (active, "selection", {"display": "125"})]:
            with self.subTest(key=key, label=node["label"]):
                previous = node[key]
                node[key] = replacement
                with self.assertRaises(ValueError):
                    check_tree(fields, target, "", ids)
                node[key] = previous

    def test_focus_audit_counts_overlapping_failures_once_per_pixel(self):
        white = Image.new("RGB", (30, 30), "white")
        host = white.copy()
        host.putpixel((10, 10), (246, 255, 255))
        host.putpixel((11, 10), (247, 255, 255))
        box = [10, 10, 5, 5]
        row = dict(name="small-plain", box=box, input=dict(box=box), focused=False)
        zones = [dict(name="viewport", box=[0, 0, 30, 30])]
        zones.extend(dict(name=k, box=box) for k in ("small-plain", "small-plain/input"))
        diff = Image.new("L", white.size)
        diff.putpixel((10, 10), 9)
        diff.putpixel((11, 10), 8)
        metrics = dict(exact={z["name"]: [1, 9] for z in zones[1:]},
                       expanded=regions(dict(regions=zones), diff))
        args = ([white, host], [white, white], 1, dict(rows=[row]), metrics, "sample")
        records, stats = audit_frame(*args)
        self.assertEqual(len(records), 2)
        self.assertEqual(stats, dict(uniqueOver8=1, fullOver8=1, summedOver8=2))
        metrics["exact"]["small-plain"] = [0, 0]
        with self.assertRaisesRegex(ValueError, "Exact score"):
            audit_frame(*args)

    def test_focus_audit_separates_color_and_position_changes(self):
        gray = Image.new("RGB", (2, 1), (96, 96, 96))
        lcd = gray.copy()
        lcd.putpixel((1, 0), (80, 96, 110))
        self.assertEqual(compare_rest([gray, lcd], [lcd, lcd], [0, 0, 2, 1]),
                         dict(webColor=[1, 0], hostColor=[1, 1], webChanges=1,
                              hostChanges=0, restOver8=0))

    def test_content_order_and_suffix_are_independent_of_paint_order(self):
        def node(template, tag, x, w, role=None, label=None, text=None):
            return dict(template=template, type=tag, role=role, label=label, text=text,
                        layoutBounds=dict(x=x, y=0, width=w, height=20))

        groups = ["medium-after", "medium-customSearch"]
        rows = [
            dict(name=groups[0], input={}, after=dict(box=[90, 0, 10, 20])),
            dict(name=groups[1], input={}, direction="rtl", before=dict(box=[80, 0, 20, 20]),
                 after=dict(box=[0, 0, 46, 20], start="12px"), dismiss=dict(box=[0, 0, 20, 20])),
        ]
        nodes = [
            node(1, "div", 0, 100, "Group", groups[0]), node(2, "input", 0, 90),
            node(3, "span", 90, 10, text="kg"),
            node(4, "div", 0, 100, "Group", groups[1]), node(5, "span", 80, 20, text="USD"),
            node(6, "input", 46, 34), node(7, "div", 0, 46),
            node(8, "text", 24, 10, text="kg"), node(9, "button", 0, 20, "Button", "clear"),
        ]
        metrics, issues = content_layout(nodes[::-1], rows)
        self.assertEqual(len(metrics), 4)
        self.assertEqual(issues, [])
        nodes[6]["layoutBounds"]["x"] += 1
        self.assertFalse(content_layout(nodes, rows)[1])
        nodes[6]["layoutBounds"]["x"] += 1
        self.assertEqual(content_layout(nodes, rows)[1],
                         [["medium-customSearch/after", "content layout", 2]])
        nodes[7]["template"] = 10
        self.assertIn(["medium-customSearch", "trailing content"], content_layout(nodes, rows)[1])
        self.assertIn(["medium-customSearch/dismiss", "content count", 0, 1],
                      content_layout(nodes[:-1], rows)[1])

    def test_relative_spacing_alone_does_not_pin_the_content(self):
        rows = []
        for size, line, icon in zip(SIZES, (16, 20, 22), (16, 20, 24), strict=True):
            for kind in KINDS:
                search = kind == "customSearch"
                width = icon if kind == "search" else 20
                height = icon if kind == "search" else line
                end = 100 - (12 + 10 + 4 + icon if search else 10)
                rows.append(dict(
                    name=size + "-" + kind, direction="ltr", box=[0, 0, 101, 40],
                    start="0px", end="0px", focused=search,
                    before=dict(box=[1, 20 - height / 2, width, height]),
                    input=dict(box=[1 + width, 1, end - width - 1, 38]),
                    after=dict(box=[end, 20 - (icon if search else line) / 2,
                                    100 - end, icon if search else line], start="12px", gap="4px"),
                    dismiss=dict(box=[100 - icon, 20 - icon / 2, icon, icon]) if search else None))
        check_content_geometry(rows)
        for parts, axis in [(("before", "input", "after", "dismiss"), 0),
                            (("input",), 1), (("dismiss",), 0)]:
            for part in parts:
                rows[-1][part]["box"][axis] += 1
            with self.assertRaises(AssertionError):
                check_content_geometry(rows)
            for part in parts:
                rows[-1][part]["box"][axis] -= 1

    def test_pairing_and_state(self):
        nodes = []
        for name in sorted(NAMES):
            nodes.append(dict(role="Group", type="div", label=name))
            nodes.append(dict(role="Textbox", type="input", label=name, disabled=False,
                              value="125", focused=False))
        rows = [dict(name="medium-both", input={}, value="125", focused=False, disabled=False)]
        self.assertEqual(list(check_state(nodes[::-1], rows)), [])
        target = parts(nodes)["medium-both/input"]
        for field, changed in (("focused", True), ("disabled", True), ("value", "")):
            target[field] = changed
            self.assertEqual(list(check_state(nodes, rows)), [["medium-both", field, changed, rows[0][field]]])
            target[field] = rows[0][field]
        for invalid in (nodes[:-1], nodes + [nodes[-1]]):
            with self.assertRaises(ValueError):
                parts(invalid)

    def test_collapsed_search_content(self):
        row = dict(name="medium-search", focused=False, before=dict(box=[1, 1, 20, 20]),
                   after=dict(box=[100, 12, 0, 0], overflow="hidden"), dismiss=dict(box=[100, 12, 20, 0]))
        self.assertEqual([p["name"] for p in pixel_parts([row])], ["medium-search/before"])
        with self.assertRaises(ValueError):
            list(pixel_parts([dict(row, focused=True)]))
        row["after"]["overflow"] = "visible"
        with self.assertRaises(ValueError):
            list(pixel_parts([row]))

    def test_exact_threshold_and_local_damage(self):
        diff = Image.new("L", (840, 432), 8)
        diff.paste(9, (10, 10, 12, 12))
        self.assertEqual(exact_pixels(diff, 1, [10, 10, 20, 20]), ([4, 9], False))
        diff.putpixel((13, 10), 9)
        self.assertEqual(exact_pixels(diff, 1, [10, 10, 20, 20]), ([5, 9], True))
        self.assertFalse(exact_pixels(diff, 1, [0, 0, 840, 432])[1])


if __name__ == "__main__":
    unittest.main()
