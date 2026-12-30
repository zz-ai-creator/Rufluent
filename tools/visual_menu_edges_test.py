"""Guard the direction, focus return and secondary content probes."""
from copy import deepcopy
import unittest

from menu_popup_edges import CAPTIONS, check_reference, check_return, root_boxes


def sample(mode):
    rtl, above = mode % 2, mode >= 2
    direction, local = ("rtl", "ltr") if rtl else ("ltr", "rtl")
    ax, ay = (368 if rtl else 96), (264 if above else 24)
    x, y = (ax - 42 if rtl else ax), (ay - 110 if above else ay + 32)
    timing = dict(duration=1, delay=0, easing="cubic-bezier(0,0,0,1)")
    states = [dict(dir=direction, focus=CAPTIONS[0], stage=stage, ms=ms, timing=[timing] * 2,
                   box=[x, y + (10 if above else -10) * (1-ms), 138, 110],
                   labels=[dict(label=v) for v in CAPTIONS], opacity=ms, hashes=[str(ms)] * 5)
              for stage in ("open", "reopen") for ms in (0, 1)]
    return dict(version="9.75.0", theme="light", scale=1, motion="reduce", dir=direction, local=local,
                setup=["Tab"] * (mode+1), open="Enter", close="Escape", states=states,
                viewport=dict(width=560, height=320), anchor=[ax, ay, 96, 32])


def node(label=None, role=None, x=0, y=0, focused=False):
    return dict(role=role, label=label, bounds=dict(x=x, y=y, width=96, height=32),
                layoutBounds=dict(x=x, y=y, width=96, height=32), focused=focused)


class RootMenuEdges(unittest.TestCase):
    def test_placement_and_slide_have_separate_checks(self):
        for mode in range(4):
            data = sample(mode)
            check_reference(data, "light", 1, "reduce", mode)
            for wrong in ("anchor", "slide", "shortcut", "reopen"):
                bad = deepcopy(data)
                if wrong == "anchor":
                    bad["anchor"][0] += 1
                elif wrong == "slide":
                    for frame in bad["states"][::2]:
                        frame["box"][1] += 20 if mode < 2 else -20
                elif wrong == "shortcut":
                    bad["states"][0]["labels"][2]["label"] = "F3"
                else:
                    bad["states"][2]["hashes"] = ["other"] * 5
                with self.subTest(mode=mode, wrong=wrong), self.assertRaises(AssertionError):
                    check_reference(bad, "light", 1, "reduce", mode)

    def test_return_to_same_button(self):
        buttons = [node("Actions", "Button", *sample(i)["anchor"][:2], i == 3) for i in range(4)]
        anchor = sample(3)["anchor"]
        check_return(buttons, 3, anchor)
        with self.assertRaises(AssertionError):
            check_return(buttons, 1, anchor)
        with self.assertRaises(AssertionError):
            check_return(buttons, 3, sample(1)["anchor"])
        with self.assertRaises(AssertionError):
            check_return(buttons + [node("Actions", "Menu")], 3, anchor)

    def test_shortcut_has_its_own_bounds(self):
        share, rename, shortcut, delete = CAPTIONS
        nodes = [node(x=1), node("Actions", "Menu"),
                 node(share, "MenuItem", focused=True), node(x=2), node(share),
                 node(rename + " F2", "MenuItem", y=34), node(x=3), node(rename), node(shortcut, x=4),
                 node(delete, "MenuItem", y=68), node(x=5), node(delete)]
        self.assertEqual([box[0] for box in root_boxes(nodes)], [1, 2, 3, 4, 5])
        nodes[8]["label"] = None
        with self.assertRaises(AssertionError):
            root_boxes(nodes)


if __name__ == "__main__":
    unittest.main()
