"""Guards for the Fluent submenu resize reference and native action order."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest

from PIL import Image

from menu_child_bounds import projected_edges
from menu_child_transition import FIELDS, PATHS, TIMES, boxes, check_reference, collect, compare, line_boxes, settled_boxes
from menu_popup_direction import SEND, SUBTITLE
from visual_matrix import digest


def example():
    settings = dict(duration=400, delay=0, easing="cubic-bezier(0, 0, 0, 1)")
    data = dict(version="9.75.0", chrome="159.0", theme="dark", scale=2, mode=2, widths=PATHS[1],
                dir="rtl", local="ltr", open="ArrowLeft", close="ArrowRight", setup=["Tab", "Enter", "Enter", "Tab"],
                timing=[settings, settings], states=[])
    origins = {900: ("left-start", 65, 109, 1, 0), 720: ("right-start", 403, 109, -1, 0),
               590: ("top", 124, -1, 0, 1)}
    for i, ms in enumerate(TIMES):
        t = (ms/400)**(1/3)
        opacity = t*t*(3-2*t)
        for stage in (("before", "after") if i else ("after",)):
            width = data["widths"][i - (stage == "before")]
            side, left, top, dx, dy = origins[width]
            x, y = left+dx*10*(1-opacity), top+dy*10*(1-opacity)
            labels = [dict(label="Mail", box=[x+11, y+11, 278, 20]),
                      dict(label=SEND+SUBTITLE, box=[x+31, y+45, 258, 54]),
                      dict(label=SUBTITLE, box=[x+33, y+85, 254, 14]),
                      dict(label="F4", box=[x+11, y+62, 16, 20])]

            def run(text, right, offset, size, height, count=1):
                fragments = [dict(x=x+right-10, y=y+offset+n*height, width=10, height=height)
                             for n in range(count)]
                return dict(text=text, font=[size, 400, height], fragments=fragments,
                            lines=count, box=dict(fragments[0], height=count*height))

            runs = [run("Mail", 287, 11, 14, 20), run(SEND, 287, 45, 14, 20, 2),
                    run(SUBTITLE, 287, 85, 10, 14), run("F4", 25, 62, 12, 20)]
            data["states"].append(dict(ms=ms, stage=stage, time=[ms, ms], focus="Mail", dir="rtl",
                                       side=side, width=width, axis=[f"{dx}px", f"{dy}px"], opacity=opacity,
                                       panel=[x, y, 300, 110], labels=labels, runs=runs))
    return data


class ChildTransition(unittest.TestCase):
    def test_draw_bounds_enclose_the_local_box_before_translating(self):
        layout = [28, 154, 257.671875, 54]
        self.assertEqual(projected_edges(layout, 1, "left-start", 100), (31, 154, 290, 208))
        self.assertEqual(projected_edges(layout, 2, "right-start", 100), (49, 308, 566, 416))
        self.assertEqual(projected_edges([438.671875, 61, 16.328125, 20], 2, "top", 400),
                         (878, 122, 910, 162))

    def check(self, ref):
        check_reference(ref, "dark", 2, 2, PATHS[1])

    def test_change_side_with_the_same_time_and_focus(self):
        record = example()
        self.check(record)
        before, after = record["states"][1:3]
        self.assertEqual(settled_boxes(before)[0], [124, -1, 300, 110])
        self.assertEqual(settled_boxes(after)[0], [403, 109, 300, 110])
        for change in (dict(opacity=0), dict(time=[50, 0]), dict(focus="Share"), dict(side="top"),
                       dict(axis=before["axis"]), dict(panel=before["panel"]), dict(stage="before")):
            bad = deepcopy(record)
            bad["states"][2].update(change)
            with self.assertRaises(AssertionError):
                self.check(bad)

    def test_fractional_union_keeps_measured_line_edges(self):
        ref = example()
        state = ref["states"][3]
        line = state["runs"][2]
        line["box"]["x"] += 0.00001
        self.assertEqual(line_boxes(state)[3][1][0], line["fragments"][0]["x"])
        self.check(ref)
        line["box"]["x"] += 0.125
        with self.assertRaises(AssertionError):
            self.check(ref)

    def test_second_title_line_cannot_move_independently(self):
        ref = example()
        title = ref["states"][4]["runs"][1]
        title["fragments"][1]["x"] -= 1
        title["box"]["x"] -= 1
        title["box"]["width"] += 1
        with self.assertRaises(AssertionError):
            self.check(ref)

    def test_score_tracks_layout_paint_and_pixels_separately(self):
        state = example()["states"][2]
        placed, drawn = settled_boxes(state), boxes(state)

        def node(index, label="", role=None, focused=False):
            return dict(role=role, label=label, focused=focused,
                        layoutBounds=dict(zip(FIELDS, placed[index], strict=True)),
                        bounds=dict(zip(FIELDS, drawn[index], strict=True)))

        tree = [node(0), node(0, "Share", "Menu"), node(1, "Mail", "MenuItem", True),
                node(1), node(1, "Mail"), node(2, f"{SEND} {SUBTITLE} F4", "MenuItem"),
                node(2), node(2, SEND), node(3, SUBTITLE), node(4, "F4")]
        result = dict(behavior="rust", requiresVm=False, steps=[dict(action="tree", ok=True, elements=tree)])
        base = Path(__file__).resolve().parents[1] / "target" / "rust"
        base.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=base) as path:
            root = Path(path)
            native = root / "native"
            native.mkdir()
            name = "rtl-after-50.png"
            img = Image.new("RGB", (1440, 720))
            img.save(root / name)
            img.save(native / name)

            def score():
                matrix = SimpleNamespace(root=native, report=dict(cases={}, issues=[]), regions=lambda *a: [])
                compare(matrix, result, "rtl", root / "rtl.json", [state], 2, [{"tree": True}])
                self.assertEqual(len(matrix.report["cases"]["rtl"]["frames"][0]["regions"]), 10)
                return [(row[2], row[3]) for row in matrix.report["issues"]]

            self.assertEqual(score(), [])
            tree[0]["layoutBounds"]["y"] += 0.25
            tree[-1]["bounds"]["x"] -= 0.5
            x, y, w, h = state["panel"]
            img.putpixel((round(2*(x+w-8)), round(2*(y+h-9))), (2, 0, 0))
            img.save(native / name)
            self.assertEqual(score(), [("panel", "layout"), ("F4", "paint"), ("panel", "pixels")])

    def test_viewport_change_does_not_advance_the_clock(self):
        base = Path(__file__).resolve().parents[1] / "target" / "rust"
        base.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=base) as path:
            root = Path(path)
            ref = example()
            for state in ref["states"]:
                shot = root / f"dark-2-2-590-{state['stage']}-{state['ms']}.png"
                shot.write_bytes(b"frozen")
                state["hashes"] = [digest(shot)]*5
            (root / "dark-2-2-590.json").write_text(json.dumps(ref), encoding="utf8")
            matrix = SimpleNamespace(args=SimpleNamespace(reference=root), root=root, add=lambda *a, **k: None)
            *_, actions = collect(matrix, "dark", 2, 2, PATHS[1])
            self.assertEqual([a["advanceMs"] for a in actions if "advanceMs" in a], [500, 50, 50, 100, 100, 100, 500])
            shots = [i for i, a in enumerate(actions) if "screenshot" in a]
            self.assertEqual(len(shots), 11)
            for a, b in zip(shots[1::2], shots[2::2], strict=True):
                self.assertEqual([list(action)[0] for action in actions[a+1:b]], ["setViewport", "assertFocused", "tree"])
            self.assertEqual(actions[-3:], [{"key": "ArrowRight"}, {"advanceMs": 500}, {"assertFocused": "Share"}])


if __name__ == "__main__":
    unittest.main()
