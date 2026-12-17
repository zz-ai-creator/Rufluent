# Modal dialog

[简体中文](dialog.zh-CN.md) · [Consumer](../examples/dialog/App.ruvue) · [Gallery](../apps/fixtures/dialog/App.ruvue) · [React trace](../catalog/dialog-react.json)

RDialog provides its boolean model to descendant triggers and emits openChange on a trigger request. RDialogTrigger takes a label, appearance and disabled state. Its default action opens outside RDialogSurface and closes inside it. Set action to open or close to override this choice. RDialogSurface contains RDialogBody, RDialogTitle, RDialogContent and RDialogActions.

The [example](../examples/dialog/Example.ruvue) gives the native dialog the same dimensions as the 800 × 600 test window. The host owns the backdrop and forwards native dismissal and trigger requests through changed. A flex container centers the surface. The 600 px maximum width, 24 px padding, 8 px gap and negative content margins follow the pinned React styles.

Run the [keyboard scenario](../examples/dialog/test.json) for initial focus, forward and reverse containment, Escape and focus restoration. The comparison additionally checks Cancel, pointer opening, backdrop dismissal, emitted booleans, title and content typography, button geometry and three color samples in light and dark at 1× and 2×.

```sh
(cd tools/reference && node dialog.cjs)
"$RUVUE" test examples/dialog/App.ruvue --backend ruvis --ruvis-path "$RUVIS" --engine quickjs --scenario examples/dialog/test.json --json
python tools/dialog.py "$RUVUE" "$RUVIS" quickjs
```

Backdrop dismissal leaves Chrome focused on the document body immediately and at 100 and 500 ms. Native focus returns to Open. The comparison retains this failure. The React modal role and title association are recorded but lack a verified native equivalent. Automatic viewport sizing, custom trigger composition, alert dialogs, non-modal behavior and motion remain open. A matching sample does not establish full screenshot parity.
