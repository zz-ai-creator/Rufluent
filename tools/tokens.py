"""Generate pilot CSS Lite providers and full, lossless theme lookup tables."""
import json
import re
import sys
from pathlib import Path

catalog = json.loads(Path("catalog/themes.json").read_text(encoding="utf8"))
themes = catalog["themes"]
order = ("webLightTheme", "webDarkTheme", "teamsLightTheme", "teamsDarkTheme",
         "teamsLightV21Theme", "teamsDarkV21Theme", "teamsHighContrastTheme")
if set(order) != set(themes):
    sys.exit("Unexpected theme names")
root = Path("crates/rufluent")
check = "--check" in sys.argv


def write(path, text):
    if check:
        if not path.is_file() or path.read_bytes() != text.encode("utf8"):
            sys.exit(f"Generated file differs: {path}")
    else:
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_text(text,encoding="utf8",newline="\n")


def table(path, rows):
    def line(row):
        values = [str(x) for x in row]
        if any(set(value) & set("\n\t\r") for value in values):
            raise ValueError("Unexpected control character in token")
        return "\t".join(values) + "\n"
    write(root / "themes" / path, "".join(map(line, rows)))


keys = sorted(themes[order[0]])
if any(sorted(t) != keys for t in themes.values()):
    raise ValueError("Inconsistent theme keys")
table("values.tsv", [["token",*order], *[[key,*(themes[t][key] for t in order)] for key in keys]])
properties = ("fontFamily","fontSize","fontWeight","lineHeight")
styles = []
for style, spec in sorted(catalog["typography"].items()):
    if set(spec) != set(properties):
        raise ValueError(style)
    tokens = [re.fullmatch(r"var\(--(\w+)\)",spec[k]).group(1) for k in properties]
    if not set(tokens).issubset(keys):
        raise ValueError(style)
    styles.append([style,*tokens])
table("typography.tsv", styles)

names = dict(brand="BrandBackground", brandHover="BrandBackgroundHover",
             brandPressed="BrandBackgroundPressed", onBrand="NeutralForegroundOnBrand",
             placeholderInk="NeutralForeground4", mutedInk="NeutralForeground2", mutedHover="NeutralForeground2Hover",
             mutedPressed="NeutralForeground2Pressed", linkHover="NeutralForeground2BrandHover",
             linkPressed="NeutralForeground2BrandPressed",
             subtleHover="SubtleBackgroundHover", subtlePressed="SubtleBackgroundPressed",
             fieldDarker="NeutralBackground3", canvas="NeutralBackground2",
             surface="NeutralBackground1", hover="NeutralBackground1Hover",
             pressed="NeutralBackground1Pressed",
             pressedStroke="NeutralStroke1Pressed", focusStroke="StrokeFocus2", ink="NeutralForeground1",
             bottomHover="NeutralStrokeAccessibleHover", accentPressed="CompoundBrandStrokePressed",
             bottomStroke="NeutralStrokeAccessible", dangerStroke="PaletteRedBorder2",
             stroke="NeutralStroke1", hoverStroke="NeutralStroke1Hover",
             disabledInk="NeutralForegroundDisabled", disabledStroke="NeutralStrokeDisabled",
             disabledSurface="NeutralBackgroundDisabled", accent="CompoundBrandStroke")
source = """<template>
  <div class="page"><slot/></div>
</template>
<style scoped>
.page {
  flex: 1 1 auto;
  flex-direction: column;
  color-scheme: light dark;
  background: var(--surface);
  color: var(--ink);
  font-size: 14px;
  font-family: "Segoe UI", sans-serif;
"""
providers = {
    "components/RTheme.ruvue": order[0:2],
    "themes/RTeams.ruvue": order[2:4],
    "themes/RTeamsV21.ruvue": order[4:6],
    "themes/RHighContrast.ruvue": (order[6],order[6]),
}
for filename, (light, dark) in providers.items():
    rules = []
    for name, token in names.items():
        a,b = (themes[t]["color"+token] for t in (light,dark))
        value = f"light-dark({a}, {b})" if light != dark else a
        rules.append(f"  --{name}: {value};")
    header = source
    header = header.replace('"Segoe UI", sans-serif', themes[light]["fontFamilyBase"])
    write(root / filename,header + "\n".join(rules) + "\n}\n</style>\n")
