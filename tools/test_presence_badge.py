"""Cross-check the mounted 96-item matrix against its four smaller consumers."""
import json
from pathlib import Path
import re
import unittest


def records(path):
    return re.findall(r'^  \{ id: .*? \}',path.read_text(encoding="utf8"),re.M)


class PresenceBatch(unittest.TestCase):
    def test_identical_inputs(self):
        source = Path("examples/presence-badge")
        gallery = Path("apps/fixtures/presence-badge")
        combined = records(source/"All.ruvue")
        self.assertEqual(len(set(combined)),96)
        self.assertEqual(combined,[row for page in ("App","More","OutOfOffice","OutOfOfficeMore")
                                   for row in records(source/(page+".ruvue"))])
        for path in source.glob("*.ruvue"):
            self.assertEqual(path.read_bytes().replace(b"../../crates",b"../../../crates"),
                             (gallery/path.name).read_bytes())

    def test_render_repeats(self):
        def load(engine):
            return json.loads(Path(f"catalog/presence-badge-{engine}.json").read_bytes())["cases"]
        quickjs,v8 = load("quickjs"),load("v8")
        self.assertEqual(set(quickjs),{"light-1","light-2","dark-1","dark-2"})
        self.assertEqual(set(quickjs),set(v8))
        for key in quickjs:
            captures=quickjs[key]["fullCaptures"]+v8[key]["fullCaptures"]
            self.assertEqual(len(captures),6)
            self.assertEqual(len(set(captures)),1,key)
            self.assertEqual(quickjs[key]["rows"],v8[key]["rows"],key)
