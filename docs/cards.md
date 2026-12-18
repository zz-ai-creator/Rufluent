# Cards

[简体中文](cards.zh-CN.md) · [Standalone example](../examples/cards/App.ruvue) · [Gallery](gallery.md)

Use `RCard` to group content and independent actions. The default surface uses the medium size, filled appearance and vertical layout. A card containing actions does not itself capture focus. Use the individual controls with Tab, Shift+Tab, Enter and Space.

| Component | Options and slots |
|---|---|
| RCard | `size` accepts small, medium and large. `appearance` accepts filled, filled-alternative, outline and subtle. `orientation` accepts horizontal and vertical. Use the default slot for content and `floatingAction` for a corner action. |
| RCardHeader | Use `header` for the title and optional `image`, `description` and `action` slots. |
| RCardFooter | Place actions in the default slot. The optional `action` slot sits at the trailing edge. |
| RCardPreview | Supply content in the default slot and an optional `logo`. Give the content its intended dimensions. |

## Selection

[Selection example](../examples/cards/Choice.ruvue)

Set `defaultSelected` to true or false for local selection, or bind `v-model:selected`. Omit both for a static card. Give each selectable card a nonempty `checkboxLabel`. Use `:selected` with `@update:selected` to accept or reject a proposed value.

Click the card body or press Enter on its checkbox to request a change. Space produces two `selectionChange` notifications with the same proposed value, matching the checkbox click and change in React. Apply that value directly. The model receives one update. Independent actions inside the card keep their own behavior. `disabled` prevents card selection.

Run `node card-choice.cjs` in `tools/reference`, then `python tools/card_choice.py CLI RUVIS ENGINE` at the workspace root. Coverage focuses on filled cards without floating actions.

## Verification

Run `node cards.cjs` and `node card-edges.cjs` from `tools/reference` with the pinned Fluent UI React 9.75.0 dependencies. From the workspace root run `python tools/cards.py CLI RUVIS ENGINE` and `python tools/card_edges.py CLI RUVIS ENGINE` for QuickJS and V8. Then run `python tools/card_pixels.py`. Reports and captures are written under `target/`. The Gallery scenario `--cards` checks independent actions, keyboard order and state retention.

Each browser image must match five consecutive captures. The standalone example checks 23 rectangles, seven buttons and eleven actions. [Nested previews](../examples/cards/Edges.ruvue) add 19 rectangles for three sizes, both orientations, a floating action and a wrapping title. Only a direct child preview cancels card padding. A wrapper preserves the inset. A standalone preview has no inherited card margins.

Geometry and color samples are checked separately from exact RGB comparisons. Full images still differ, including shadows. Whole-card activation without selection, grouped focus, forced colors, automatic title association and grid layout for tall header images remain open.
