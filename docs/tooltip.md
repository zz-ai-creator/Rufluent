# Tooltip

[简体中文](tooltip.zh-CN.md) · [Standalone example](../examples/tooltip/App.ruvue) · [Gallery](../apps/gallery/src/App.ruvue)

Wrap a single trigger in `RTooltip`. Keep the action on the trigger. Use a popover for interactive content.

```html
<script setup lang="ts">
import { RButton, RTooltip } from "rufluent"
</script>
<template>
  <RTooltip content="Save changes" relationship="description">
    <RButton label="Save"/>
  </RTooltip>
</template>
```

## Accessible text

| relationship | Effect |
| --- | --- |
| description | Adds a description even while the hint is hidden. The trigger keeps its name. |
| label | Uses the hint text as the accessible name unless the trigger supplies an explicit accessible label. |
| inaccessible | Adds neither a label nor a description. Use only for redundant hints. |

## Behavior

The default position is `above-center` with a 4 px gap. Set `positioning="below-start"` to anchor below the leading edge. Set `appearance="inverted"` to use the inverted surface.

Pointer entry and keyboard focus start the show timer. Both `showDelay` and `hideDelay` default to 250 ms. Moving onto the hint cancels a pending dismissal. Moving to a second trigger while a hint is visible skips the initial delay. Blur and Escape dismiss the hint. The hint never takes keyboard focus. Listen to `visibleChange` for a boolean on each visibility change.

## Verification

The example covers three text relationships, default and custom delays, pointer and keyboard switching, Escape and focus retention. The browser comparison requires five matching captures per image. See `target/tooltip` for per-engine results and `target/tooltip-gallery` for application traces. Exact RGB differences remain in shadows and text rendering. Arrow placement, rich content, controlled visibility and screen reader speech are outside the verified scope.

```sh
(cd tools/reference && node tooltip.cjs)
for engine in quickjs v8; do
  python tools/tooltip.py "$RUVUE" "$RUVIS" "$engine"
  python tools/preset_gallery.py "$RUVUE" --ruvis-path "$RUVIS" --engine "$engine" --tooltip
done
```
