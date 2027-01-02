"""Regression checks for provider coverage, including entries without their own rendered node."""
from pathlib import Path
import unittest

from provider_coverage import plan
from theme_candidates import scan


class ProviderCoverage(unittest.TestCase):
    def test_standalone_entries(self):
        inventory, jobs = plan(standalone=True)
        self.assertEqual(set(inventory), set().union(*map(set, jobs.values())))
        for name in jobs:
            self.assertRegex(Path(name).read_text(encoding="utf8"), r"<template\s+[^>]*\btitle=")
        self.assertTrue(inventory["RButton"]["families"])
        self.assertTrue(inventory["RInput"]["families"])

    def test_remaining_entries(self):
        inventory, jobs = plan()
        seen = set().union(*map(set, jobs.values()))
        seen.update(name for name, entry in inventory.items() if entry["gallery"])
        self.assertEqual(set(inventory), seen)

    def test_no_direct_light_dark_in_component_styles(self):
        # The theme must be able to override the document color scheme.
        self.assertEqual(list(scan(Path(__file__).resolve().parents[1])), [])


if __name__ == "__main__":
    unittest.main()
