# RPopover

[简体中文](popover.zh-CN.md) · [Example](../examples/popover/App.ruvue) · [Gallery](../apps/fixtures/popover/App.ruvue) · [React](../catalog/popover-react.json) · [QuickJS](../catalog/popover-quickjs.json)

RPopover owns a boolean model. RPopoverTrigger accepts label and disabled and exposes the expanded state through RButton. RPopoverSurface receives size and appearance from the nearest RPopover. Small, medium and large apply 12, 16 and 20 px of padding. The default surface uses neutral colors. Brand and inverted surfaces use contrasting text. A secondary RButton resolves its own neutral foreground even inside those surfaces.

The example supplies an anchored dialog after the trigger and forwards dismissal through changed. The host dimensions are calculated from the action width, two content rows, gap, padding and border. The three explicit below-start examples exercise actions, Escape and pointer dismissal. The fourth leaves React positioning at its default above-center placement. The native host currently uses vertical flipping with start alignment. The default example therefore differs in both axes. All four examples still need automatic focus on the first interactive descendant. Arrow placement, focus trapping, hover activation and intrinsic sizing remain open.

## Comparison

Use the locked dependencies in tools/reference and Chrome. Each theme and scale runs one continuous ten-action sequence. Open and close events, expanded states, focus, button rectangles, surface samples and the Review glyph bounds are checked. The screenshots compare at 1× and 2× in light and dark. A matching color at the expected location cannot prove correct placement when the background has the same color. Keep the separate geometry check.

```sh
(cd tools/reference && node popover.cjs)
python tools/popover.py "$RUVUE" "$RUVIS" quickjs
python tools/audit.py --require-parity
```
