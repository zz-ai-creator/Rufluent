"""Validate the physical and inherited edges of a column resize control."""
import unittest

from table_resize_direction import accessible_header, check_state, probes, table_nodes


class ResizeDirectionTests(unittest.TestCase):
    def header(self, rtl, local_rtl):
        name, owner = (240, 20) if local_rtl else (20, 200)
        center = name if rtl else name + 180
        return dict(provider="rtl" if rtl else "ltr", local="rtl" if local_rtl else "ltr",
                    text=["Name", "Owner", "דוח 2026", "عمر"], focus="Resize name",
                    actions=[{"pointerMove": [center, 84]}],
                    boxes=[[20, 68, 400, 78], [name, 68, 180, 32.5], [owner, 68, 220, 32.5],
                           [name, 100.5, 180, 45], [owner, 100.5, 220, 45], [center-8, 68, 16, 32]],
                    handle=dict(rule=["7px", "8px", "1px"] if rtl else ["8px", "7px", "1px"],
                                hover=True, opacity=1, hidden="true", value="180 pixels", label="Resize column"))

    def test_rule_tracks_provider_even_at_outer_table_edge(self):
        for mode, (rtl, local, x) in enumerate(((False, False, 200), (True, True, 239),
                                               (True, False, 19), (False, True, 420))):
            state = self.header(rtl, local)
            check_state(state, 9*mode+7)
            self.assertEqual(probes(state, 5), ([[x-1, 84], [x, 84], [x+1, 84]], []))
            for field in ("boxes", "handle", "actions"):
                wrong = dict(state)
                wrong[field] = self.header(not rtl, local)[field]
                with self.assertRaises(AssertionError):
                    check_state(wrong, 9*mode+7)

    def test_width_is_exposed_on_header_while_resizing(self):
        state = self.header(True, False)
        state["ax"] = [dict(role="columnheader", name=n) for n in ("Name", "Owner")]
        self.assertEqual(accessible_header(state), (["Name", "Owner"], None))
        state["handle"]["hidden"] = "false"
        state["ax"].append(dict(role="separator", name="Resize column",
                                attrs=dict(focused=True, valuetext="", orientation="horizontal")))
        with self.assertRaises(AssertionError):
            accessible_header(state)
        state["ax"][0]["name"] = "Name 180 pixels"
        self.assertEqual(accessible_header(state)[1]["valuetext"], "")
        state["ax"][2]["attrs"]["valuetext"] = "180 pixels"
        with self.assertRaises(AssertionError):
            accessible_header(state)

    def test_moving_separator_in_paint_order_does_not_reorder_cells(self):
        nodes = [dict(role=k, template=i) for i, k in enumerate(
            ("Table", "ColumnHeader", "Separator", "ColumnHeader", "Cell", "Cell"))]
        self.assertEqual([n["template"] for n in table_nodes(nodes[::-1])], [0, 1, 3, 4, 5, 2])
        with self.assertRaises(AssertionError):
            table_nodes(nodes + [nodes[2]])


if __name__ == "__main__":
    unittest.main()
