"""Check the Badge icon margins and root padding against Fluent 9.75.0 tokens."""
import argparse
import json
from pathlib import Path
import tempfile

from ruvis_pin import run_native


SIZES = ("small", "medium", "large", "extra-large")
POSITIONS = ("before", "after")


def fixture():
    rows = []
    for direction in ("ltr", "rtl"):
        for theme in ("standard", "custom"):
            rows.append(f'<RFluentProvider dir="{direction}"><div class="row {theme}">')
            for size in SIZES:
                for pos in POSITIONS:
                    rows.append(f'<RBadge size="{size}" icon-position="{pos}">'
                                '<template #icon>F</template>123</RBadge>')
            rows.append("</div></RFluentProvider>")
    return """<template>
<window title="Badge spacing" width="860px" height="240px"><div class="page">
""" + "\n".join(rows) + """
</div></window>
</template>
<script lang="rust">
use rufluent::views::{RBadge,RFluentProvider};
#[derive(Default)]
struct State {}
</script>
<style scoped>
.page {display:flex;flex-direction:column;gap:6px;}
.row {display:flex;gap:12px;height:36px;align-items:center;}
.custom {--spacingHorizontalXXS:5px;--spacingHorizontalXS:7px;--spacingHorizontalSNudge:10px;}
</style>
"""


def measure(nodes, rtl, custom):
    """Return logical icon edge, inter-content gap and text edge in CSS pixels."""
    xx, xs, sn = (5, 7, 10) if custom else (2, 4, 6)
    results = []
    for index, node in enumerate(nodes):
        if node["text"] != "F":
            continue
        badge, slot, icon, text, stroke = nodes[index-2:index+3]
        if (text["text"] != "123" or badge["layoutBounds"] != stroke["layoutBounds"]
                or slot["layoutBounds"] != icon["layoutBounds"]):
            raise ValueError("Unexpected badge subtree")
        size, pos = divmod(len(results), 2)
        outer, mark, caption = (n["layoutBounds"] for n in (badge, icon, text))
        icon_left = (pos == 0) != rtl
        left, right = (mark, caption) if icon_left else (caption, mark)
        start = left["x"] - outer["x"]
        gap = right["x"] - left["x"] - left["width"]
        end = outer["x"] + outer["width"] - right["x"] - right["width"]
        actual = [start, gap, end] if icon_left else [end, gap, start]
        inset = (xx, xs, xs, sn)[size]
        expected = [inset, xx + (xs if size == 3 else xx), inset + xx]
        results.append(dict(size=SIZES[size], position=POSITIONS[pos], rtl=rtl,
                            custom=custom, actual=actual, expected=expected))
    if len(results) != 8:
        raise ValueError("Expected four sizes and both icon positions")
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cli", type=Path)
    parser.add_argument("renderer")
    args = parser.parse_args()
    parent = Path("examples/badges/target")
    parent.mkdir(exist_ok=True)
    root = Path(tempfile.mkdtemp(dir=parent, prefix="spacing-")).resolve()
    entry = root / "BadgeSpacing.rv"
    entry.write_text(fixture(), encoding="utf8")
    scenario = root / "tree.json"
    scenario.write_text('[{"tree":true}]', encoding="utf8")
    matrix = root / "matrix.json"
    matrix.write_text(json.dumps([dict(id=f"light-{z}", theme="light", motion="reduce",
                                       scale=z, scenario=str(scenario)) for z in (1, 2)]), encoding="utf8")
    trace = root / "trace.json"
    print(root, flush=True)
    proc = run_native(args.renderer, trace, [args.cli, "test", "-p", "rufluent-badges", str(entry)],
                      matrix=matrix)
    if proc.returncode:
        raise RuntimeError(f"Host failed, see {trace}")
    checks = []
    for case in json.loads(trace.read_bytes())["cases"]:
        result = case["result"]
        step, = result["steps"]
        if result["behavior"] != "rust" or result["requiresVm"] or not step["ok"] or step["action"] != "tree":
            raise ValueError("Expected a native Rust tree")
        nodes = sorted(step["elements"], key=lambda n: n["id"])
        icons = [i for i, node in enumerate(nodes) if node["text"] == "F"]
        if len(icons) != 32:
            raise ValueError("Incomplete spacing matrix")
        for row in range(4):
            group = nodes[icons[8*row]-2:icons[8*row+7]+3]
            for item in measure(group, row >= 2, bool(row % 2)):
                checks.append(dict(case=case["id"], **item))
    (root / "spacing.json").write_text(json.dumps(checks, indent=2), encoding="utf8")
    failures = sum(item["actual"] != item["expected"] for item in checks)
    print(f"{failures} differences in {len(checks)} badges")
    return int(bool(failures))


if __name__ == "__main__":
    raise SystemExit(main())
