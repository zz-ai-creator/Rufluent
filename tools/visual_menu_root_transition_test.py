"""Guards for paired menu samples across a vertical placement change."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest

from menu_popup_edges import CAPTIONS, check_return
from menu_root_bounds import retained_f2
from menu_root_transition import check_reference, collect, origin, settled_boxes
from visual_matrix import digest


def fixture():
    effect = dict(duration=1, delay=0, easing="cubic-bezier(0, 0, 0, 1)")
    data = dict(version="9.75.0", chrome="159.0", theme="light", scale=1, motion="reduce",
                dir="rtl", initial=336, setup=["Tab", "Tab"], timing=[effect, effect], states=[])
    for ms, stage, height, y in ((0, "before", 336, 166), (0, "after", 240, 44),
                                 (1, "before", 240, 34), (1, "after", 336, 176)):
        labels = [dict(label=label, box=[x, y+dy, w, 20], text=[x+2, y+dy, w-4, 19])
                  for label, (x, dy, w) in zip(CAPTIONS, (
                      (337, 11, 116), (357.328125, 45, 95.671875), (337, 45, 16.328125), (337, 79, 116)),
                      strict=True)]
        data["states"].append(dict(
            ms=ms, stage=stage, height=height, labels=labels, panel=[326, y, 138, 110],
            anchor=[368, 144, 96, 32], focus=CAPTIONS[0], time=[ms, ms], dir="rtl", local="ltr",
            placement="top-start" if height == 240 else "bottom-start",
            axis=["0px", "1px" if height == 240 else "-1px"], opacity=ms))
    return data


ARGS = ("light", 1, "reduce", "rtl", 336)


class RootTransitionTests(unittest.TestCase):
    def test_only_the_exact_resting_f2_projection_is_retained(self):
        state = fixture()["states"][-1]
        row = dict(name="box/F2", peak=1, layout=[337, 221, 16.328125, 20],
                   expected=[337, 221, 354, 241], actual=[337, 221, 353, 241])
        self.assertTrue(retained_f2(state, 1, 1, row))
        self.assertFalse(retained_f2(state, 1, 400, row))
        for field, value in (("name", "text/F2"), ("peak", 2), ("actual", [338, 221, 354, 241]),
                             ("actual", [337, 221, 352, 241]), ("layout", [337, 221, 16.33, 20])):
            with self.subTest(field=field, value=value):
                self.assertFalse(retained_f2(state, 1, 1, {**row, field: value}))

    def test_corner_alignment_changes_only_when_the_overhang_no_longer_fits(self):
        data = fixture()
        positions = ((320, 16, 16, "bottom-end"), (372, 42, 0, "top-start"),
                     (372, 42, 0, "top-start"), (370, 41, 41, "bottom-end"))
        for state, (width, trigger, panel, placement) in zip(data["states"], positions, strict=True):
            dx = panel - state["panel"][0]
            state.update(width=width, placement=placement)
            state["anchor"][0] = trigger
            state["panel"][0] = panel
            for label in state["labels"]:
                for field in ("box", "text"):
                    label[field][0] += dx
        check_reference(data, *ARGS, corners=True)
        with self.assertRaises(AssertionError):
            check_reference(data, *ARGS)
        changed = deepcopy(data)
        changed["states"][1]["placement"] = "top-end"
        with self.assertRaises(AssertionError):
            check_reference(changed, *ARGS, corners=True)
        # Simply clamping the overflowing preferred placement would leave x at zero.
        data["states"][-1]["panel"][0] = 0
        with self.assertRaises(AssertionError):
            check_reference(data, *ARGS, corners=True)

    def test_corner_alignment_mirrors_the_provider(self):
        for width, align, left, right in ((370, "end", 41, 191), (372, "start", 0, 234),
                                          (374, "start", 1, 235), (320, "end", 16, 166)):
            for direction, x in (("rtl", left), ("ltr", right)):
                state = dict(dir=direction, height=240, width=width, placement="top-" + align)
                self.assertEqual(origin(state), (x, 34))

    def test_resize_preserves_both_clocks_and_the_shortcut(self):
        data = fixture()
        check_reference(data, *ARGS)
        self.assertEqual(settled_boxes(data["states"][1]), settled_boxes(data["states"][2]))
        for field, value in (("time", [1, 0]), ("axis", ["0px", "1px"]), ("opacity", 0),
                             ("focus", "Delete"), ("local", "rtl"), ("placement", "top-start")):
            changed = deepcopy(data)
            changed["states"][-1][field] = value
            with self.subTest(field=field), self.assertRaises(AssertionError):
                check_reference(changed, *ARGS)
        data["states"][1]["labels"][2]["text"][0] += 0.01
        with self.assertRaises(AssertionError):
            check_reference(data, *ARGS)

    def test_no_time_advance_between_paired_frames(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            data = fixture()
            key = "light-1-reduce-rtl-336"
            for state in data["states"]:
                path = root / f"{key}-{state['stage']}-{state['ms']}.png"
                path.write_bytes(path.name.encode())
                state["hashes"] = [digest(path)] * 5
            (root / (key+".json")).write_text(json.dumps(data), encoding="utf8")
            matrix = SimpleNamespace(args=SimpleNamespace(reference=root), root=root, add=lambda *a, **kw: None)
            actions = collect(matrix, *ARGS)[-1]
            shots = [i for i, action in enumerate(actions) if "screenshot" in action]
            self.assertEqual(len(shots), 4)
            for i, height in ((0, 240), (2, 336)):
                self.assertEqual(actions[shots[i]+1:shots[i+1]], [
                    {"setViewport": {"width": 560, "height": height, "scale": 1}},
                    {"assertFocused": CAPTIONS[0]}, {"tree": True}])
            self.assertEqual(actions[shots[1]+1], {"advanceMs": 1})
            path.write_bytes(b"changed")
            with self.assertRaises(AssertionError):
                collect(matrix, *ARGS)

    def test_escape_must_restore_the_same_actions_button(self):
        buttons = [dict(role="Button", label="Actions", focused=x == 368,
                        bounds=dict(x=x, y=144, width=96, height=32)) for x in (96, 368)]
        check_return(buttons, 1, [368, 144, 96, 32], count=2)
        with self.assertRaises(AssertionError):
            check_return(buttons, 0, [96, 144, 96, 32], count=2)


if __name__ == "__main__":
    unittest.main()
