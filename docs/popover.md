# RPopover

[简体中文](popover.zh-CN.md) · [Example](../examples/popover/App.ruvue) · [Gallery](../apps/gallery/src/App.ruvue)

Use `#trigger` for an RPopoverTrigger and the default slot for RPopoverSurface. RPopover owns the anchored dialog and measures its contents. Bind `v-model` to track visibility and listen to `openChange` for open and dismissal requests. The trigger accepts `label` and `disabled`. The surface inherits `size` (small, medium or large) and `appearance` (neutral, inverted or brand). Padding is 12, 16 or 20 px respectively by size.

The default placement is `above-center`. Use `positioning="below-start"` to align with the leading edge below the trigger. Opening focuses the first available action. Escape and a press on blank space restore trigger focus. A click on another button moves focus to that button.

## Verification

The example covers four surfaces and ten actions per theme and scale. The comparison records five consecutive browser frames per capture, focus, expanded state, events, button bounds, text bounds and surface color. Reports in `target/popover` separate RGB differences inside and outside the surface. Both count towards the exact comparison. The current box shadow differs from the sequential drop shadows in React. Arrow placement, hover activation, focus trapping and screen reader output remain unverified.

```sh
(cd tools/reference && node popover.cjs)
for engine in quickjs v8; do
  python tools/popover.py "$RUVUE" "$RUVIS" "$engine"
  python tools/preset_gallery.py "$RUVUE" --ruvis-path "$RUVIS" --engine "$engine" --popover
done
```
