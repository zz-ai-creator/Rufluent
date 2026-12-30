"""Exercise the inline drawer scorer in memory, without a browser or renderer."""
import unittest

from PIL import Image

from nav_drawer_direction import areas, deviation, geometry, marker_box, regions


def fixture():
    header = dict(box=[20, 68, 259, 30], padding="5px 24px 5px 14px")
    body = dict(box=[20, 98, 259, 40])
    footer = dict(box=[20, 138, 259, 40])
    home = dict(name="Home", current="page", disabled=False, box=[30, 98, 245, 40], text=[40, 108, 38.5, 19])
    profile = dict(name="Profile", current="false", disabled=False, box=footer["box"], text=[30, 148, 40, 19])
    drawer = dict(name="Workspace", dir="ltr", box=[20, 68, 260, 110], border=["0px", "1px"],
                  title="Projects", titleBox=[34, 73, 49, 19], parts=[header, body, footer], buttons=[home, profile])
    nodes = []

    def add(tag, bounds, role=None, label=None, text=None, current=None, hidden=False, focused=False):
        nodes.append(dict(type=tag, template=len(nodes), role=role, label=label, text=text,
                          disabled=False, current=current, focused=focused, accessibilityHidden=hidden,
                          layoutBounds=dict(zip(("x", "y", "width", "height"), bounds, strict=True))))

    add("button", [20, 20, 96, 32], "Button", "Reverse", focused=True)
    add("div", drawer["box"], "Navigation", "Workspace")
    add("div", header["box"])
    add("text", [34, 73, 221, 20], text="Projects")
    for part, item in zip([body, footer], [home, profile], strict=True):
        add("div", part["box"])
        add("div", item["box"])
        add("button", item["box"], "Button", item["name"], current=item["current"])
        add("span", [*item["text"][:3], 20], text=item["name"])
        if item is home:
            add("span", [24, 108, 4, 20], hidden=True)
    return dict(drawers=[drawer], focus="Reverse"), nodes


class DrawerScorerTest(unittest.TestCase):
    def test_anonymous_line_and_ink_are_independent(self):
        state, tree = fixture()
        web = Image.new("RGB", (644, 324), "white")
        web.paste("black", (35, 75, 82, 90))
        issues = []
        scores = geometry(state, list(reversed(tree)), web, web, 1, issues)
        self.assertEqual(issues, [])
        self.assertEqual(scores["Projects line"], 0)
        self.assertEqual(scores["Home label"], 1)
        native = Image.new("RGB", web.size, "white")
        native.paste("black", (37, 75, 84, 90))
        geometry(state, tree, web, native, 1, issues)
        self.assertEqual([issue[0] for issue in issues], ["Projects ink"])

    def test_semantics_and_width(self):
        state, tree = fixture()
        web = Image.new("RGB", (644, 324), "white")
        web.paste("black", (35, 75, 82, 90))
        tree[0]["focused"] = False
        home = next(node for node in tree if node["label"] == "Home")
        home.update(current="false", disabled=True)
        issues = []
        geometry(state, tree, web, web, 1, issues)
        self.assertEqual([issue[0] for issue in issues], ["Focus", "Controls"])
        # Each edge is only 1px out, but the width is 2px out.
        self.assertEqual(deviation([1, 0, 38, 10], [0, 0, 40, 10]), 2)

    def test_indicators_and_flat_samples(self):
        state, _ = fixture()
        drawer = state["drawers"][0]
        self.assertEqual(marker_box(dict(drawer, dir="rtl"), drawer["buttons"][0]), [277, 108, 4, 20])
        pair = dict(regions=list(areas(state)), scale=1)
        diff = Image.new("L", (644, 324))

        def flagged():
            return [row["name"] for row in regions(pair, diff) if row["flagged"]]

        diff.putpixel((26, 118), 1)
        self.assertEqual(flagged(), [])
        diff.putpixel((26, 118), 2)
        self.assertEqual(flagged(), ["Home indicator"])
        diff.putpixel((26, 118), 0)
        # With a 4px margin the marker crop is 12 by 28. Four pixels exceed 1%.
        diff.paste(9, (24, 108, 27, 109))
        self.assertEqual(flagged(), [])
        diff.putpixel((27, 108), 9)
        self.assertEqual(flagged(), ["Home indicator"])


if __name__ == "__main__":
    unittest.main()
