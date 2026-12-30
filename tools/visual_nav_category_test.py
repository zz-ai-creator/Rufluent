"""Protect the category timing and clipping checks independently of the host."""
import unittest

from nav_category_motion import check_reference, geometry


def element(x, y, height, *, label=None, focused=False, expanded=None, tail=None):
    return dict(label=label, focused=focused, role="Button" if label else None,
                expanded=expanded, elementId=tail,
                layoutBounds=dict(x=x, y=y, width=240, height=height))


def partial():
    # The first item intersects the group. The second begins exactly at its clip.
    rows = [
        dict(name="Files", focused=True, expanded="true", header=[20, 20, 240, 40],
             slot=[232, 30, 20, 20], tail=[20, 100, 240, 12],
             items=[dict(name="Drafts", box=[20, 60, 240, 40]),
                    dict(name="Published", box=[20, 100, 240, 40])]),
        dict(name="Projects", focused=False, expanded="false", header=[280, 20, 240, 28],
             slot=[288, 24, 20, 20], tail=[280, 48, 240, 12], items=[]),
    ]
    tree = [
        element(20, 20, 40, label="Files", focused=True, expanded=True),
        element(20, 60, 40, label="Drafts"),
        element(20, 100, 12, tail="files-end"),
        element(280, 20, 28, label="Projects", expanded=False),
        element(280, 48, 12, tail="projects-end"),
    ]
    for index, node in enumerate(tree):
        node["template"] = index * 2
    return tree, rows


class CategoryTests(unittest.TestCase):
    def test_layer_order_does_not_change_source_order(self):
        tree, rows = partial()
        shuffled = [tree[1], tree[3], tree[0], tree[2], tree[4]]
        self.assertEqual(geometry(shuffled, rows, []), geometry(tree, rows, []))
        tree[0]["template"] = tree[1]["template"]
        self.assertRaises(ValueError, geometry, shuffled, rows, [])
        tree[0]["template"] += 1
        self.assertRaises(AssertionError, geometry, shuffled, rows, [])

    def test_visible_rows_and_sibling_position(self):
        tree, rows = partial()
        zones = []
        errors = geometry(tree, rows, zones)
        self.assertEqual(len(zones), 8)
        self.assertEqual(len(errors), 5)
        self.assertEqual(max(errors.values()), 0)
        tree[2]["layoutBounds"]["y"] += 2
        self.assertEqual(geometry(tree, rows, [])["Files end"], 2)

    def test_unclipped_item_at_boundary(self):
        tree, rows = partial()
        tree.insert(2, dict(element(20, 100, 40, label="Published"), template=3))
        self.assertRaises(AssertionError, geometry, tree, rows, [])

    def test_focus_or_expansion_lost(self):
        for field in ("expanded", "focused"):
            tree, rows = partial()
            tree[0][field] = False
            self.assertRaises(AssertionError, geometry, tree, rows, [])

    def test_final_frame_only_is_insufficient(self):
        states = [dict(section=s, open=opened, ms=ms) for s in range(2)
                  for opened, ms in [(False, None), (True, 1), (False, 1)]]
        for reduced in (True, False):
            self.assertRaises(AssertionError, check_reference, states, reduced)
