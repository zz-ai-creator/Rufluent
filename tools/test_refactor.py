"""Check public coverage and the mapping from React themes to package CSS."""
import json
from pathlib import Path
import re
import tomllib
import unittest

from theme_css import sheets


class ComponentPlan(unittest.TestCase):
    package = Path("crates/rufluent")

    def test_all_sources_have_one_owner(self):
        plan = json.loads(Path("catalog/refactor.json").read_bytes())
        index = (self.package / "src/index.ts").read_text()
        exports = re.findall(r"default as (R\w+)", index)
        assigned = sum(plan["exports"].values(), [])
        self.assertCountEqual(exports, assigned)
        self.assertEqual(len(assigned), len(set(assigned)))
        internal = sum(plan["internal"].values(), [])
        sources = [p.stem for p in (self.package / "components").rglob("*.ruvue")]
        sources.extend(p.stem for p in (self.package / "themes").rglob("*.ruvue"))
        self.assertCountEqual(sources, assigned + internal)
        self.assertTrue(set(sum(plan["additions"].values(), [])).isdisjoint(sources))

    def test_theme_sources_and_exports(self):
        source = json.loads(Path("catalog/themes.json").read_bytes())
        manifest = tomllib.loads((self.package / "Cargo.toml").read_text())
        paths = manifest["package"]["metadata"]["ruvue"]["styles"]
        folder = self.package / "themes"
        table = (folder / "values.tsv").read_text(encoding="utf8").splitlines()
        names = table[0].split("\t")[1:]
        self.assertCountEqual(names, source["themes"])
        self.assertEqual(len(table), 460)
        for line in table[1:]:
            key, *values = line.split("\t")
            self.assertEqual(values, [str(source["themes"][name][key]) for name in names])
        for name, expected in sheets(source):
            actual = (self.package / paths[name + ".css"]).read_text(encoding="utf8")
            self.assertEqual(actual.split("\n", 1)[1], expected)
        styles = (folder / "typography.tsv").read_text().splitlines()
        self.assertEqual(len(styles), 17)
        for line in styles:
            name, *tokens = line.split("\t")
            self.assertEqual(list(source["typography"][name].values()), [f"var(--{s})" for s in tokens])
