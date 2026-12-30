"""Generate named Fluent preset entry points without duplicating rendering or styles."""
from pathlib import Path
import sys

kit = Path("crates/rufluent")
names = (
    "Body1", "Body1Strong", "Body1Stronger", "Body2",
    "Caption1", "Caption1Strong", "Caption1Stronger", "Caption2", "Caption2Strong",
    "Subtitle1", "Subtitle2", "Subtitle2Stronger", "Title1", "Title2", "Title3",
    "LargeTitle", "Display",
)
template = """<template>
  <RText class="{preset}"><slot/></RText>
</template>
<script lang="rust">
use crate::views::RText;
#[derive(Default)]
struct State {{}}
</script>
"""


def emit(path, content):
    if "--check" in sys.argv:
        if path.read_text() != content:
            raise SystemExit(f"Outdated entry point {path}")
    else:
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_bytes(content.encode())


manifest = kit / "Cargo.toml"
marker = "# Named text presets from tools/text_presets.py"
entries = []
for name in names:
    file = f"src/typography/R{name}.rv"
    entries.append(f'R{name} = "{file}"')
    emit(kit / file, template.format(preset=name[:1].lower()+name[1:]))
end = "# End named text presets"
prefix, section = manifest.read_text().split(marker)
_, suffix = section.split(end)
emit(manifest, prefix + marker + "\n" + "\n".join(entries) + "\n" + end + suffix)
