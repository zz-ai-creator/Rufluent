# RDrawer

[简体中文](drawer.zh-CN.md) · [Example](../examples/drawer/App.ruvue) · [Gallery](../apps/fixtures/drawer/App.ruvue) · [React](../catalog/drawer-react.json) · [QuickJS](../catalog/drawer-quickjs.json)

RDrawer lays out the shared surface. Position defaults to start, with end and bottom alternatives. Size defaults to small (320 px). Medium uses 592 px, large uses 940 px and full fills the available axis. The panel is capped by its container. RDrawerHeaderTitle accepts a heading and an optional action slot. RDrawerBody scrolls between RDrawerHeader and RDrawerFooter.

ROverlayDrawer supplies a backdrop and emits openChange(false) on backdrop activation. The consumer supplies the modal dialog and owns visibility. RInlineDrawer takes layout space and accepts separator. The example keeps its inline content mounted with v-show. The [conditional mount probe](../examples/probes/LazySlots.ruvue) isolates an initialization failure when a component with reactive properties starts under a false v-if. Default unmounting, automatic viewport dimensions, motion, accessible naming, RTL and focus restoration remain open.

## Reproduction

Use the pinned dependencies in tools/reference and Chrome. Run from the repository root.

```sh
(cd tools/reference && node drawer.cjs)
python tools/drawer.py "$RUVUE" "$RUVIS" quickjs
python tools/audit.py --require-parity
```

The 1024 × 720 fixture compares 19 states at 1× and 2× in light and dark. Each environment covers seven opening configurations and captures five identical browser frames for each. The checks cover change events, three action rectangles, heading size and weight, focus traversal, visibility and solid colors. Full screenshot differences are recorded separately. All seven closures per environment fail the no-focus check. Chrome leaves focus on the document body while native focus remains inside the window. The current report covers QuickJS.
