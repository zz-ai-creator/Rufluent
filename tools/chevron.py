"""Project the attributed Fluent ChevronDownRegular asset into a Ruvue slot."""
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

icons = Path("crates/rufluent/icons")
root = ET.parse(icons/"fluent/ChevronDownRegular.svg").getroot()
path, = list(root)
if (root.get("viewBox") != "0 0 20 20" or path.tag != "{http://www.w3.org/2000/svg}path"
        or path.get("fill") != "currentColor" or not path.get("d")):
    raise ValueError("Expected one currentColor chevron path")
source = f"""<script setup lang="ts">
const props = defineProps<{{ small: boolean; large: boolean; disabled: boolean }}>()
</script>
<template>
  <svg class="icon" :class="{{ small: small, large: large, muted: disabled }}" viewBox="{root.get('viewBox')}"><path fill="currentColor" d="{path.get('d')}"/></svg>
</template>
<style scoped>
.icon {{ width: 20px; height: 20px; flex: none; color: var(--bottomStroke); }}
.small {{ width: 16px; height: 16px; }}
.large {{ width: 24px; height: 24px; }}
.muted {{ color: var(--disabledInk); }}
</style>
"""
target = icons/"RChevronDown.ruvue"
if "--check" in sys.argv:
    if target.read_bytes() != source.encode("utf8"):
        raise SystemExit("Stale ChevronDown projection")
else:
    target.write_text(source,encoding="utf8",newline="\n")
