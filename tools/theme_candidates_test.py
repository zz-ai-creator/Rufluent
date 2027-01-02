"""Keep the static candidate inventory separate from visual failures."""
import unittest

from theme_candidates import batches, candidates


class ThemeCandidates(unittest.TestCase):
    def test_batch_reach_aliases_and_distinct_roles(self):
        provider = """
        :where(.provider[data-theme="webLight"]) { --colorA: #aaaaaa; --colorB: #aaaaaa; --colorC: #aaaaaa; }
        :where(.provider[data-theme="webDark"]) { --colorA: #ffffff; --colorB: #FFFFFF; --colorC: #bbbbbb; }
        """
        rows = [dict(file=f, entries=e, group=g, value=v) for f, e, g, v in [
            ("a", ["A"], "surface", "light-dark(#aaaaaa,#ffffff)"),
            ("a", ["A", "B"], "foreground", "light-dark(#aaaaaa, #FFFFFF)"),
            ("b", ["B"], "foreground", "light-dark(#aaaaaa,#ffffff)"),
            ("c", ["C"], "surface", "light-dark(black,white)"),
        ]]
        groups = batches(rows, provider)
        self.assertEqual((len(groups), sum(len(g["uses"]) for g in groups)), (3, 4))
        self.assertEqual(groups[0]["entries"], ["A", "B"])
        self.assertEqual(groups[0]["files"], 2)
        self.assertEqual(groups[0]["tokenCandidates"], ["colorA", "colorB"])
        self.assertFalse(groups[-1]["tokenCandidates"])
        with self.assertRaises(ValueError):
            batches(rows, "")

    def test_nested_fallback_and_an_independent_layer(self):
        css = """.ring:focus {
  box-shadow: var(--shadow, 0 0 2px light-dark(rgba(0,0,0,.1),black),
                  0 1px 2px var(--key,light-dark(red,blue))),
              0 0 0 1px light-dark(white,black);
}"""
        row, = candidates(css, False)
        self.assertEqual((row["group"], row["value"], row["line"]), ("focus", "light-dark(white,black)", 4))

    def test_only_style_blocks_and_real_functions(self):
        text = """<template>light-dark(a,b)</template>
<style scoped>/* light-dark(c,d) */.item {content: 'light-dark(e,f);{}'}</style>
<style>@media (width > 0px) {
  .item {color: color-mix(in srgb, light-dark(white,black), blue)}
}</style>"""
        row, = candidates(text, True)
        self.assertEqual((row["group"], row["line"], row["value"]), ("foreground", 4, "light-dark(white,black)"))

    def test_shadow_layers_and_following_declaration(self):
        css = ".x {box-shadow: 0 0 light-dark(red,blue), 0 1px light-dark(a,b); background:light-dark(c,d)}"
        self.assertEqual([r["group"] for r in candidates(css, False)], ["shadow", "shadow", "surface"])
