# Rufluent component architecture and acceptance

[简体中文](refactor.zh-CN.md)

Use [Fluent UI React 9.75.0](../catalog/react-v9.json) for behavior and appearance. Existing components supply regression cases. Assess each export independently. The [manifest](../catalog/refactor.json) assigns each of 83 exports, four internal implementations and two additions to one primary stage. Previous results do not establish current conformance.

## R1 · Workspace and theme

Use Ruvue c30f2b1c25a626c615cfaadd4a096deaa964fe5b. This includes stylesheet reuse from e39c543, ancestor selector pruning from 38f6329 and support for logical text alignment and visible glyph overflow. Check the workspace, isolated package imports and asset ownership. Validate 459 tokens per theme and 17 typography presets. Extract shared CSS and rerun behavior, visual and performance baselines.

`RTheme`

## R2 · Typography and media

Review all 17 named presets starting with RBody1. Follow with text, label associations, icons, image loading and avatar fallback. Check mixed scripts, wrapping, direction, fonts and line height.

`RBody1`, `RBody1Strong`, `RBody1Stronger`, `RBody2`, `RCaption1`, `RCaption1Strong`, `RCaption1Stronger`, `RCaption2`, `RCaption2Strong`, `RDisplay`, `RLargeTitle`, `RSubtitle1`, `RSubtitle2`, `RSubtitle2Stronger`, `RTitle1`, `RTitle2`, `RTitle3`, `RText`, `RLabel`, `RIcon`, `RImage`, `RAvatar`

## R3 · Basic components

Check sizes, appearances, content slots, split actions, disabled behavior, keyboard activation, focus and progress semantics. Repeat menu integration in R6.

`RBadge`, `RButton`, `RCompoundButton`, `RCounterBadge`, `RDivider`, `RSplitButton`, `RMenuButton`, `RPresenceBadge`, `RProgressBar`, `RToggleButton`

## R4 · Forms

Add RTextarea and review internal RFieldSurface and RSpinButton. Exercise IME, selection, undo, validation, descriptions, required fields, rejected controlled updates and group navigation.

`RCheckbox`, `RField`, `RInput`, `RRadio`, `RRadioGroup`, `RSelect`, `RSwitch`

## R5 · Composition

Exercise nested contexts, single and multiple selection, insertion and removal, roving focus, disclosure motion and intrinsic sizing.

`RAccordion`, `RAccordionHeader`, `RAccordionItem`, `RAccordionPanel`, `RBreadcrumb`, `RBreadcrumbButton`, `RBreadcrumbDivider`, `RBreadcrumbItem`, `RCard`, `RCardFooter`, `RCardHeader`, `RCardPreview`, `RTab`, `RTabList`

## R6 · Overlays

Add RTooltip and review internal RMenuItemSurface. Check anchoring, stacking, outside presses, nested close order, Escape, Tab and focus restoration.

`RDialog`, `RDialogActions`, `RDialogBody`, `RDialogContent`, `RDialogSurface`, `RDialogTitle`, `RDialogTrigger`, `RDrawer`, `RDrawerBody`, `RDrawerFooter`, `RDrawerHeader`, `RDrawerHeaderTitle`, `RInlineDrawer`, `RMenu`, `RMenuDivider`, `RMenuGroup`, `RMenuGroupHeader`, `RMenuItem`, `RMenuItemCheckbox`, `RMenuItemRadio`, `RMenuItemSwitch`, `RMenuList`, `RMenuPopover`, `RMenuSubTrigger`, `RMenuTrigger`, `ROverlayDrawer`, `RPopover`, `RPopoverSurface`, `RPopoverTrigger`

## R7 · Integration

Reconcile isolated consumers, Gallery examples, API documentation and package contents. Replay the full behavior and visual matrix. Compare performance under identical workloads. List remaining failures with minimal reproductions.

## Implementation and evidence

Expose R-prefixed components through src/index.ts. Keep one implementation entry per component. Prefer semantic elements, CSS Lite cascade and shared tokens, component composition and Vue scripts. Reserve native bridges for platform requirements. Share styling and logic by responsibility while preserving distinct semantics. Avoid legacy adapters and coordinate, color or DPI adjustments to match screenshots.

Record React properties and defaults, slots, structure, event order and controlled and uncontrolled models for each component. Exercise isolated imports and Gallery examples on QuickJS and V8 in light and dark at 1× and 2×. Verify keyboard, focus, accessible names, roles, values and states. Require five identical reference frames after fonts and layout settle. Compare solid colors exactly and geometry within one logical pixel. Retain full pixel differences and classify rasterization separately. Leave missing coverage open.

Baseline fixtures include the [Gallery](../catalog/gallery.json), [typography](../catalog/typography-quickjs.json) and [browser workload](../catalog/performance-full-react.json). Use an 800×600 window with one editor and 100 buttons of height 32px. Measure cold and warm launch, idle, scroll, edits, batch updates and a 100ms stall. Separate build time, save-to-visible latency and runtime costs.

## Package styles

Use `@import "rufluent/webLightTheme.css";` and `@import "rufluent/typography.css";` inside a scoped style block. Apply `webLightTheme` to a container and `body1` to a descendant. Import the corresponding file for each additional theme. The class names match the keys in [themes.json](../catalog/themes.json). Each stylesheet defines the theme variables on its own class. Use `var(--colorNeutralForeground1)` and `var(--colorNeutralBackground1)` for the foreground and background. The typography stylesheet uses inherited variables with Web defaults.

Run `python tools/theme_css.py --check` to compare the generated CSS with the catalog. Run `python tools/check_theme_css.py <cli> --ruvis-path <renderer> --engine quickjs` and repeat with `v8`. The isolated consumer uses an alias, imports all seven themes and switches the regular weight token at runtime. This checks CSS resolution independently of component behavior.

## Typography presets

Import a named component with `import { RBody1 } from "rufluent"` and supply text in its default slot. The [generator](../tools/presets.py) creates thin named wrappers. The private RPresetLine handles alignment, wrapping, block layout, italic and underline. The exported stylesheet supplies family, size, line height and weight. RBody1 maps to React Body1 with 14px text, 20px line height and weight 400. Text wraps and aligns to the start by default. Full browser inline layout, strikethrough, truncation and justified alignment remain open.

Check sources with `python tools/presets.py --check`. Capture a stable reference with `node typography.cjs` in tools/reference. From the repository root run `python tools/typography.py <cli> <renderer> quickjs` for the preset set and `python tools/preset_consumer.py <cli> RBody1 --ruvis-path <renderer> --engine quickjs` for isolated imports, text updates, focus order and style isolation. Repeat both with v8. Exercise the Gallery with `python tools/preset_gallery.py <cli> --ruvis-path <renderer> --engine quickjs --theme light --scale 1` for each engine, theme and scale. Run `python tools/preset_results.py RBody1` after all eight combinations. Retain pixel differences.

Run `node preset-alignment.cjs` in tools/reference to capture stable React alignment and wrapping samples for each preset. After the isolated consumer, run `tools/preset_alignment.py` with the same arguments including the component name to check both writing directions, centered ancestor isolation and wrapping. The RBody1 basic contract is covered. Screen reader behavior and fallback fonts remain unverified.

Use `python tools/preset_raster.py` to check all row crops against the original images. The default text and alignment fixtures have independent pixel counts. The alignment fixture compares the full ink and its middle band to account for descenders crossing into adjacent rows. Keep raw differences even when geometry passes.

For `RText`, capture `node typography.cjs text` and `node preset-alignment.cjs RText` in tools/reference. Run `python tools/typography.py <cli> <renderer> <engine> text` for both engines. Each engine builds one isolated consumer and replays all four configurations against the same binary. Run the consumer, alignment and Gallery checks above, then `python tools/preset_results.py RText`. The 14 rows cover ten sizes and four weights. These checks do not establish inline flow, ellipsis, strikethrough, justified text, screen reader output or fallback across font families.

## Performance replay

Run `python tools/performance_fixtures.py` first. Run these scripts in order and repeat with v8. Images and measurement data stay in target/performance. Both first and repeat transactions record actual host cache hits. Elapsed time includes CLI startup, compilation, script execution, offscreen rendering and screenshot writes. Display latency and idle resources require separate measurements.

```sh
python tools/performance_visual.py <cli> <renderer> quickjs
python tools/performance_report.py quickjs
python tools/performance_candidate.py <cli> <renderer> quickjs
python tools/performance_replay.py <cli> --ruvis-path <renderer> --engine quickjs
```
