"""Keep library names distinct from React exports and Ruvue primitives."""
import json
from pathlib import Path
import re
import unittest


class ComponentNames(unittest.TestCase):
    def test_exports(self):
        root = Path("crates/rufluent")
        index = root / "src/index.ts"
        mapping = {}
        for line in index.read_text(encoding="utf8").splitlines():
            name, spec = re.fullmatch(r'export \{ default as (R[A-Z]\w*) \} from "([^"]+)"', line).groups()
            self.assertEqual((index.parent / spec).resolve(strict=True).stem, name)
            self.assertNotIn(name[1:], mapping)
            mapping[name[1:]] = name
        self.assertEqual(mapping, json.loads(Path("catalog/inventory.json").read_bytes())["rufluentExports"])
        for original in ("Text", "Button", "Input", "Avatar", "Radio", "RadioGroup"):
            self.assertEqual(mapping[original], "R" + original)
        for path in root.rglob("*.ruvue"):
            self.assertRegex(path.stem, r"^R[A-Z]")
            self.assertNotRegex(path.stem, r"^RR[A-Z]")

    def test_imports_and_primitives(self):
        root = Path("crates/rufluent").resolve()
        for directory in ("apps", "examples", "crates"):
            for path in Path(directory).rglob("*.ruvue"):
                source = path.read_text(encoding="utf8")
                self.assertIsNone(re.search(r"</?(Window|Text)\b", source), path)
                for alias, spec in re.findall(r"""import (\w+) from ['"]([^'"]+\.ruvue)['"]""", source):
                    target = (path.parent / spec).resolve(strict=True)
                    if target.is_relative_to(root):
                        self.assertEqual(alias, target.stem, path)
