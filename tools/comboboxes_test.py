"""Check Combobox host grouping and saved-run selection without a compiler."""
from contextlib import redirect_stderr
from io import StringIO
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import comboboxes


class ComboboxGroups(unittest.TestCase):
    args = ["comboboxes", "cli", "renderer", "base", "--include", "editing", "edit",
            "--include", "freeform", "free"]

    def exercise(self, argv, failures=()):
        calls = []

        def record(_, suites, saved):
            group = tuple(suites)
            calls.append((group, saved))
            return SimpleNamespace(report={"issues": [group] if group in failures else []})

        with patch.object(sys, "argv", argv), patch.object(comboboxes, "run", record):
            code = comboboxes.main()
        return code, calls

    def test_host_selection_and_failure_retention(self):
        code, calls = self.exercise(self.args, [("default", "editing")])
        self.assertEqual(code, 1)
        self.assertEqual(calls, [(("default", "editing"), None), (("freeform",), None)])

    def test_recheck_combined_and_separate_captures(self):
        both = self.args + ["--recheck", "app", "--recheck", "free"]
        self.assertEqual(self.exercise(both),
                         (0, [(("default", "editing"), Path("app")), (("freeform",), Path("free"))]))
        split = self.args + ["--recheck", "base", "--recheck", "edit", "--recheck", "free"]
        self.assertEqual(self.exercise(split),
                         (0, [(("default",), Path("base")), (("editing",), Path("edit")),
                              (("freeform",), Path("free"))]))

    def test_single_capture_and_reversed_group(self):
        single = self.args[:4] + ["--editing"]
        self.assertEqual(self.exercise(single + ["--recheck", "saved"]),
                         (0, [(("editing",), Path("saved"))]))
        self.assertEqual(self.exercise(single + ["--include", "default", "base"]),
                         (0, [(("editing", "default"), None)]))

    def test_invalid_requested_set_never_starts_a_host(self):
        for extra in (["--recheck", "app"], ["--recheck", "unused"] * 4,
                      ["--include", "default", "more"], ["--include", "unknown", "other"]):
            with self.subTest(extra=extra), redirect_stderr(StringIO()), \
                    patch.object(sys, "argv", self.args + extra), patch.object(comboboxes, "run") as run:
                with self.assertRaises(SystemExit) as error:
                    comboboxes.main()
                self.assertEqual(error.exception.code, 2)
                run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
