"""Check that preview reuse preserves test event recording."""
import json
import os
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

import preview


class PreviewHostTest(unittest.TestCase):
    def test_test_and_tree_builds_are_distinct_in_both_orders(self):
        for first, second in (("tree", "test"), ("test", "tree")):
            with self.subTest(first=first), patch.dict(os.environ, RUFLUENT_REUSE_PREVIEW="1"), \
                    patch.object(preview, "_builds", {}), patch.object(preview, "fingerprint", return_value={}), \
                    patch.object(preview, "digest", return_value="digest"), \
                    patch.object(Path, "resolve", autospec=True, side_effect=lambda p, **kw: p), \
                    patch.object(preview.subprocess, "run") as execute:
                def build(command, **options):
                    result = dict(ok=True, engine="quickjs", executable="target/ruvue/" + command[1])
                    return subprocess.CompletedProcess(command, 0, json.dumps(result))
                execute.side_effect = build
                for action in (first, second):
                    preview.run(["cli", action, "App.ruvue", "--backend", "ruvis", "--ruvis-path", "renderer"])
                self.assertEqual([call.args[0][1] for call in execute.call_args_list], [first, second])
