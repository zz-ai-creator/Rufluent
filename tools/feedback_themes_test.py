"""Feedback capture checks that do not depend on a running native host."""
from unittest import TestCase

from feedback_themes import edges
from skeletons import item_boxes


class FeedbackTests(TestCase):
    def tree(self):
        labels = {4: "Profile", 9: "Details", 14: "Preview", 17: "Nested"}
        return [dict(template=i, type="div", busy=True if i in labels else None,
                     role="ProgressBar" if i in labels else None, label=labels.get(i))
                for i in range(22)]

    def test_leaves_can_be_clipped_or_drawn_after_their_parent(self):
        expected = [2, 5, 7, 10, 12, 15, 18, 20]
        tree = self.tree()
        clipped = [n for n in tree if n["template"] - 1 not in expected]
        for nodes in (tree, clipped, reversed(tree)):
            self.assertEqual([n["template"] for n in item_boxes(nodes)], expected)

    def test_missing_placeholder_is_not_replaced_by_the_effect(self):
        tree = self.tree()
        del tree[10]
        with self.assertRaises(KeyError):
            item_boxes(tree)

    def test_mislabelled_nested_group_is_rejected(self):
        tree = self.tree()
        tree[17]["label"] = "Preview"
        with self.assertRaises(AssertionError):
            item_boxes(tree)

    def test_reject_degenerate_feedback_area(self):
        with self.assertRaises(AssertionError):
            edges([12, 16, 0, 4])
        self.assertEqual(edges([12, 16, 100, 4]), (12, 16, 112, 20, 100, 4))
