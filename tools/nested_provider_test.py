import re
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from nested_provider import score


class NestedProviderTest(unittest.TestCase):
    def test_generated_palette_inheritance_and_precedence(self):
        root = Path(__file__).resolve().parents[1]
        css = (root / "crates/rufluent/src/provider.css").read_text(encoding="utf-8")
        # Keep duplicate declarations visible before converting the block to a map.
        palettes = []
        for selector, body in re.findall(r"^(:where[(][.]provider[^{}\n]*)\s*\{([^{}]+)\}", css, re.M):
            pairs = re.findall(r"^\s*(--[\w-]+):\s*([^;]+);", body, re.M)
            if pairs:
                self.assertEqual(len(pairs), len(dict(pairs)), selector)
                palettes.append((selector.strip(), dict(pairs)))
        names = ["webLight", "webDark", "teamsLight", "teamsDark", "teamsLightV21",
                 "teamsDarkV21", "teamsHighContrast"]
        # The nested and named selectors have equal specificity. Source order
        # determines whether an explicit theme can replace inherited colors.
        self.assertEqual(palettes.pop(), (":where(.provider) :where(.provider)", {
            "--fontFamilyBase": "inherit", "--fontFamilyMonospace": "inherit",
            "--fontFamilyNumeric": "inherit",
        }))
        self.assertEqual([selector for selector, _ in palettes], [
            ":where(.provider)", ":where(.provider)", ':where(.provider) :where(.provider:not([data-theme="auto"]))',
            *(f':where(.provider[data-theme="{name}"])' for name in names),
        ])
        light, dark, nested, *themes = [tokens for _, tokens in palettes]
        dark_rule, = re.findall(
            r"@media\s*\(prefers-color-scheme:\s*dark\)\s*\{\s*:where\(\.provider\)\s*\{([^{}]+)\}\s*\}",
            css,
        )
        self.assertEqual(dict(re.findall(r"^\s*(--[\w-]+):\s*([^;]+);", dark_rule, re.M)), dark)
        self.assertEqual(len(light), 459)
        self.assertEqual([light, dark], themes[:2])
        self.assertEqual(nested, dict.fromkeys(light, "inherit"))
        for name, tokens in zip(names, themes, strict=True):
            self.assertEqual(tokens.keys(), light.keys(), name)
            self.assertNotIn("inherit", tokens.values(), name)

    def test_complete_blocks_including_edges_and_alpha(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "probe.png"
            for scale in (1, 2):
                h, w = 60 * scale, 240 * scale
                image = Image.new("RGBA", (w, h * 3), "#0a0a0a")
                image.paste("#f0f0f0", (0, 2 * h, w, 3 * h))
                image.save(path)
                self.assertTrue(all(v["changed"] == 0 for v in score(path, scale).values()))
                with self.assertRaises(ValueError):
                    score(path, 3 - scale)
                image.paste("#f0f0f0", (0, h, w, 2 * h))
                image.putpixel((0, h - 1), (10, 10, 10, 254))
                image.putpixel((w - 1, 2 * h), (240, 240, 242, 255))
                image.save(path)
                self.assertEqual(score(path, scale), {
                    "webDark": dict(peak=1, changed=1),
                    "directionOnly": dict(peak=230, changed=w * h),
                    "webLight": dict(peak=2, changed=1),
                })


if __name__ == "__main__":
    unittest.main()
