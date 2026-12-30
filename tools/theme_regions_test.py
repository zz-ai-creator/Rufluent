import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from PIL import Image

from theme_regions import score


class ThemeRegionsTest(unittest.TestCase):
    def test_transformed_and_untransformed_boxes_are_checked_separately(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            web = root / "rest.png"
            Image.new("RGB", (20, 20)).save(web)
            matrix = SimpleNamespace(root=root, report=dict(issues=[], cases={}),
                                     regions=lambda *args: [])
            box = dict(x=2, y=0, width=10, height=10)
            node = {"layoutBounds": box, "bounds": dict(box, x=5)}
            rows = [dict(name=name, box=[0, 0, 10, 10]) for name in ("rail", "thumb")]
            score(matrix, dict(behavior="rust", requiresVm=False,
                               steps=[dict(ok=True, elements=[]), dict(ok=True)]),
                  "test", 1, root / "ref.json", [{"tree": True}, {"screenshot": web.name}],
                  [(web, rows)], size=(20, 20), find_parts=lambda _: dict(rail=node, thumb=node),
                  probes=lambda _: [], transformed=("thumb",))
            self.assertEqual(matrix.report["issues"], [
                ["rest", "rail", "layout", 2], ["rest", "thumb", "draw", 5]])

    def test_state_pointers_and_clipped_probe(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            web = root / "web" / "rest.png"
            web.parent.mkdir()
            image = Image.new("RGB", (20, 20))
            image.save(web)
            image.putpixel((2, 2), (2, 0, 0))
            image.save(root / web.name)
            actions = [{"tree": True}, {"screenshot": web.name}]
            result = dict(behavior="rust", requiresVm=False,
                          steps=[dict(ok=True, elements=[]), dict(ok=True)])
            for frames, pointer in (([(web, [])], "/states/0"),
                                    ({"custom-rest": (web, [])}, "/states/custom-rest")):
                with self.subTest(pointer=pointer):
                    zones = {}
                    matrix = SimpleNamespace(root=root, report=dict(issues=[], cases={}),
                                             regions=lambda w, s, r, p: zones.setdefault(p, []))
                    score(matrix, result, "light", 1, root / "ref.json", actions, frames,
                          size=(20, 20), find_parts=lambda nodes: {}, probes=lambda row: [],
                          extra_regions=lambda rows: [
                              dict(name="outside", box=[0, 0, 4, 4], probes=[(2, 2)])])
                    self.assertEqual(list(zones), [pointer])
                    self.assertEqual([z["name"] for z in zones[pointer]], ["viewport", "outside"])
                    self.assertEqual(matrix.report["issues"], [["rest", "outside", "expanded", 0, 2]])
