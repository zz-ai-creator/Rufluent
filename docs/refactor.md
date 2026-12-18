# Rufluent component architecture and acceptance

[简体中文](refactor.zh-CN.md)

Use [Fluent UI React 9.75.0](../catalog/react-v9.json) for behavior and appearance. Existing components supply regression cases. Assess each export independently. The [manifest](../catalog/refactor.json) assigns each of 84 exports, six internal implementations and one planned addition to one primary stage. Previous results do not establish current conformance.

## R1 · Workspace and theme

Use Ruvue 701d27ac6d798ab3f97ddb660310962e7843ea54. This includes stylesheet reuse from e39c543, ancestor selector pruning from 38f6329 and support for logical text alignment and visible glyph overflow. Check the workspace, isolated package imports and asset ownership. Validate 459 tokens per theme and 17 typography presets. Extract shared CSS and rerun behavior, visual and performance baselines.

`RHighContrast`, `RTheme`

## R2 · Typography and media

Review all 17 named presets starting with RBody1. Follow with text, label associations, icons, image loading and avatar fallback. Check mixed scripts, wrapping, direction, fonts and line height.

`RBody1`, `RBody1Strong`, `RBody1Stronger`, `RBody2`, `RCaption1`, `RCaption1Strong`, `RCaption1Stronger`, `RCaption2`, `RCaption2Strong`, `RDisplay`, `RLargeTitle`, `RSubtitle1`, `RSubtitle2`, `RSubtitle2Stronger`, `RTitle1`, `RTitle2`, `RTitle3`, `RText`, `RLabel`, `RIcon`, `RImage`, `RAvatar`

## R3 · Basic components

Check sizes, appearances, content slots, split actions, disabled behavior, keyboard activation, focus and progress semantics. Repeat menu integration in R6.

`RBadge`, `RButton`, `RCompoundButton`, `RCounterBadge`, `RDivider`, `RSplitButton`, `RMenuButton`, `RPresenceBadge`, `RProgressBar`, `RToggleButton`

## R4 · Forms

Review the internal RFieldSurface. Exercise IME, selection, undo, validation, descriptions, required fields, rejected controlled updates and group navigation.

`RCheckbox`, `RField`, `RInput`, `RTextarea`, `RRadio`, `RRadioGroup`, `RSelect`, `RSpinButton`, `RSwitch`

## R5 · Composition

Exercise nested contexts, single and multiple selection, insertion and removal, roving focus, disclosure motion and intrinsic sizing.

`RAccordion`, `RAccordionHeader`, `RAccordionItem`, `RAccordionPanel`, `RBreadcrumb`, `RBreadcrumbButton`, `RBreadcrumbDivider`, `RBreadcrumbItem`, `RCard`, `RCardFooter`, `RCardHeader`, `RCardPreview`, `RTab`, `RTabList`

## R6 · Overlays

Review RTooltip and internal RMenuItemSurface. Check anchoring, stacking, outside presses, nested close order, Escape, Tab and focus restoration.

`RDialog`, `RDialogActions`, `RDialogBody`, `RDialogContent`, `RDialogSurface`, `RDialogTitle`, `RDialogTrigger`, `RDrawer`, `RDrawerBody`, `RDrawerFooter`, `RDrawerHeader`, `RDrawerHeaderTitle`, `RInlineDrawer`, `RMenu`, `RMenuDivider`, `RMenuGroup`, `RMenuGroupHeader`, `RMenuItem`, `RMenuItemCheckbox`, `RMenuItemRadio`, `RMenuItemSwitch`, `RMenuList`, `RMenuPopover`, `RMenuSubTrigger`, `RMenuTrigger`, `ROverlayDrawer`, `RPopover`, `RPopoverSurface`, `RPopoverTrigger`, [`RTooltip`](tooltip.md)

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

For `RLabel`, capture `node labels.cjs` and `node label-association.cjs` in tools/reference. Run the commands below from the repository root for QuickJS and V8. The checks cover the seven label variants, decorative marker exclusion, focus transfer, dynamic association, checkbox events and remounting in the Gallery. A pointer click on a disabled target leaves the checkbox unchanged. Named activation must return RV9401 for that target. Accessibility tree checks do not establish screen reader output.

~~~sh
python tools/labels.py <cli> <renderer> <engine>
python tools/label_association.py <cli> <renderer> <engine>
python tools/preset_gallery.py <cli> --engine <engine> --ruvis-path <renderer> --labels
~~~

For `RIcon`, run `node icon-component.cjs` in tools/reference. Then run `python tools/icon_component.py <cli> <renderer> <engine>` and `python tools/preset_gallery.py <cli> --engine <engine> --ruvis-path <renderer> --icons` from the repository root. The fixture uses the same ChevronDownRegular path as React Icons 2.0.344 at 16, 20, 24 and 32 pixels. It checks decorative icons, accessible names, title changes, tab order, geometry and exact RGB output. Inspect the per-engine reports in target/icon-quickjs and target/icon-v8.

For `RImage`, capture `node images.cjs` in tools/reference. Run `python tools/images.py <cli> <renderer> <engine>` from the repository root. The example loads images from two packages, switches sources, exercises failure and recovery and checks intrinsic size, block width, fit and one-axis sizing in both flex and block containers. The Gallery Status scenario above also verifies image replacement and restoration.

For `RAvatar`, pass `ariaLabel` for a custom accessible name. Otherwise the root uses `name`, then initials. An unnamed placeholder with no initials is decorative and hidden from assistive technology. React keeps an unnamed image role for that case. The root retains its identity while the photo loads or falls back. Run `tools/avatar.py`, `tools/avatar_icon.py` and `tools/avatar_identity.py` with the same arguments as `tools/images.py`. Use `python tools/avatar_edges.py` after both engines to distinguish the fixed layout samples from the original ink-relative samples. Keep the exact pixel results separately.

Use `badge="busy"` to add a presence badge. Supply a localized `badgeLabel` for the status or use `ariaLabel` for the complete accessible name. The `badge` slot accepts custom content. Choose a matching diameter of 6, 10, 12, 16, 20 or 28 px for avatar widths below 28, from 28, 40, 56, 64 or 96 px respectively. Set `rtl` to place the badge on the left. The cutout exposes the background beneath the image and the activity ring.

Run `node avatar-badge.cjs` and `node avatar-status.cjs` in tools/reference. From the repository root, run `python tools/avatar_badge.py <cli> <renderer> <engine> <case>` and `python tools/avatar_status.py <cli> <renderer> <engine> <case>` for each engine and each of `light-1`, `light-2`, `dark-1` and `dark-2`. The interaction fixture checks focus traversal, accessible names, removal and restoration of the photo badge, and the custom RTL slot.

After both engines finish all cases, run `python tools/avatar_badge_report.py` to verify browser frames and compare engine output.

## Buttons

`RButton` defaults to medium size, rounded corners and secondary appearance. A disabled button leaves the tab order. Set `disabledFocusable` to retain keyboard focus while preventing activation, even when `disabled` is also set. Put icons in the `icon` slot. Give an icon-only button an `ariaLabel`. Small, medium and large icon-only buttons measure 24, 32 and 40 px respectively. The `pressed` event carries the label or the accessible name for an icon-only button.

Run `node button-contract.cjs` in tools/reference. From the repository root, run `python tools/button_contract.py <cli> <renderer> <engine> <case>` for all four cases above and `python tools/preset_gallery.py <cli> --ruvis-path <renderer> --engine <engine> --buttons` for both engines. The report counts differences in corners, icons, button bodies and surrounding pixels separately. All regions contribute to the exact comparison.

## Badges

`RBadge` defaults to a filled, circular, medium brand badge. Supply content in the default slot and an icon in the `icon` slot. Set `iconPosition="after"` to place the icon after the text. Badges stay outside the tab order.

`RCounterBadge` hides zero by default. Set `showZero` to display it. Counts above `overflowCount` display the limit followed by a plus sign, with 99 as the default limit. Custom content takes precedence over generated counts. The `dot` option displays a 6 px dot. Both components share a private `RBadgeSurface` and allow larger icons to extend beyond the dot.

In tools/reference run `node badge.cjs` and `node counter-badge.cjs`. From the repository root run `python tools/badge.py <cli> <renderer> <engine>`, `python tools/counter_badge.py <cli> <renderer> <engine>` and `python tools/preset_gallery.py <cli> --ruvis-path <renderer> --engine <engine> --badges` for both engines. Then run `python tools/badge_edges.py`. Reports in target/badge and target/counter-badge distinguish scanline geometry from exact pixel comparisons.

## Divider

`RDivider` renders a horizontal separator by default. Use `vertical` to change both layout and semantic orientation. Default slot content labels the separator. Use `alignContent` (start, center or end) and `inset` for placement.

Run `node divider.cjs` in tools/reference. For each engine, run the following commands from the repository root.

```sh
python tools/divider.py <cli> <renderer> <engine>
python tools/preset_gallery.py <cli> --ruvis-path <renderer> --engine <engine> --dividers
```

## Progress bar

`RProgressBar` takes an `ariaLabel` and optional `value`, `max`, `color`, `shape` and `thickness`. The maximum defaults to 1 and falls back to 1 for nonpositive inputs. Values are clamped between zero and the maximum. Values above 0.01 use a 300 ms ease transition for width. Omitting the value leaves the current value unset. The indeterminate bar moves across the rail every three seconds. With reduced motion enabled, the bar spans the rail and pulses instead. Inside an `RField`, the label names the bar and validation messages precede hints and explicit descriptions. Pass `color` to override the validation color. Use `ariaLabel` when there is no field label.

Run `node progress.cjs` and `node progress-fields.cjs` in tools/reference. Then run the following commands from the repository root for each engine. Frames and numerical results are in `target/progress`. Unstable reference frames block the affected comparison and fail the overall check.

```sh
python tools/progress.py <cli> <renderer> <engine>
python tools/progress_fields.py <cli> <renderer> <engine>
python tools/preset_gallery.py <cli> --ruvis-path <renderer> --engine <engine> --progress
```

After both engines finish, run `python tools/progress_report.py` to verify all 92 screenshot pairs. Differences from the browser and unstable references still fail the check.

## Toggle button

`RToggleButton` shares `components/button.css` with `RButton` and owns its checked styles. Set `defaultChecked` for local state or use `v-model:checked` for two-way binding. A parent can accept or decline updates using `:checked` with `@update:checked`. Activation emits `pressed` before requesting a change. The inspection field `ariaPressed` tracks the persistent selection. The `pressed` field tracks a held key or pointer. A button with `disabledFocusable` accepts focus and ignores activation.

See `examples/button/Toggle.ruvue`. Run `node toggle.cjs` in tools/reference, then run these commands from the repository root for each engine.

```sh
python tools/toggle.py <cli> <renderer> <engine>
python tools/preset_gallery.py <cli> --ruvis-path <renderer> --engine <engine> --toggles
```

## Performance replay

The fixture generator reads the original button Git object from commit `6a2fd2c`. Use a checkout that includes that history.

Run `python tools/performance_fixtures.py` first. Run these scripts in order and repeat with v8. Images and measurement data stay in target/performance. Both first and repeat transactions record actual host cache hits. Elapsed time includes CLI startup, compilation, script execution, offscreen rendering and screenshot writes. Display latency and idle resources require separate measurements.

The visual report records every failing frame and returns a nonzero status. The timing replay runs independently and cannot override a visual failure.

```sh
python tools/performance_visual.py <cli> <renderer> quickjs
python tools/performance_report.py quickjs
python tools/performance_candidate.py <cli> <renderer> quickjs
python tools/performance_replay.py <cli> --ruvis-path <renderer> --engine quickjs
```

The historical workload and the current React reference are checked independently. After capturing both engines, run `node performance-focus.cjs` in `tools/reference`, then `python tools/performance_focus.py` from the root. The browser moves the pointer away after each activation. The comparison covers the entire focused row, including its corners. Both comparisons retain nonzero exit codes on pixel differences.

## Compound and split buttons

`RCompoundButton` combines a label with optional `secondaryContent`. Supply the secondary text as a property or a named slot. When using custom content, provide `ariaLabel` for the full accessible name. The button emits `pressed` with the primary label. `disabledFocusable` retains keyboard focus without invoking the action.

`RSplitButton` exposes two independent buttons. The main action emits `pressed`, and the menu trigger emits `menuPressed`. Use `menuLabel` to distinguish the trigger from the main action. Without it, the main action supplies the name. The `menu` slot hosts a popup linked to the surrounding `RMenu`. See `examples/split-button/Buttons.ruvue` for selection and dismissal.

From `tools/reference`, run `node compound.cjs` and `node split-button.cjs`. From the repository root, run these commands for both engines.

```sh
python tools/compound.py <cli> <renderer> <engine>
python tools/split_button.py <cli> <renderer> <engine>
python tools/preset_gallery.py <cli> --ruvis-path <renderer> --engine <engine> --buttons
```

The compound button trace records pointer button state, CSS focus visibility, and Fluent keyboard focus separately. It checks three rows of the top edge at each scale and compares the entire frame. The split button trace checks the two focus targets, menu expansion, command order, and separator color. A passing geometry check does not clear a pixel mismatch.

## Menu button

Use `RMenuButton` in `RMenu` to toggle a popup, or set `expanded` explicitly for an independent trigger. Supply the caption with `label` or the default slot. A text caption supplies the accessible name unless `ariaLabel` overrides it. Supply an explicit name for icon-only actions. The `icon` slot replaces the arrow when the button has no caption. The `menuIcon` slot customizes the arrow.

See `examples/menu-button/Slots.ruvue`. Run `node menu-button.cjs` from `tools/reference`, then `python tools/menu_button.py <cli> <renderer> <engine>` from the root. The Gallery uses the same `--buttons` scenario as the split button.

## Presence badge

`RPresenceBadge` exposes an image with a status name. The default is `available` at medium size. Set `ariaLabel` for a localized or contextual name. An out-of-office flag appends “out of office” unless the status already carries that name. The graphic in the `icon` slot is decorative. The badge has no keyboard action.

The public consumer in `examples/presence-badge` exercises eight statuses, six sizes and both values of `outOfOffice`. Generate references with `node presence-badge.cjs` and `node presence-slot.cjs` in `tools/reference`. Run each command separately for QuickJS and V8 from the root. The first comparison writes its report even when pixel or solid-color checks fail. The update replay requires that report.

```sh
python tools/presence_badge.py <cli> <renderer> <engine>
python tools/presence_slot.py <cli> <renderer> <engine>
python tools/presence_updates.py <cli> <renderer> <engine>
python tools/preset_gallery.py <cli> --ruvis-path <renderer> --engine <engine> --presence
```

## Multiline input

Import `RTextarea` from `rufluent`. The [standalone example](../examples/textarea/Fields.ruvue) shows a local model, initial values, and a controlled value. Use `v-model` for two-way editing. For validation before accepting edits, bind `:modelValue` and handle `@update:modelValue`. The handler receives the proposed string including newlines. Leaving the supplied value unchanged rejects the edit.

Set `ariaLabel` or supply a label through `RField`. The editor inherits field size, description, required and validation state. The default appearance is `outline`, the size is `medium` and resizing is off. The `resize` options are `none`, `vertical`, `horizontal` and `both`. Read-only editors remain in the tab order. Disabled editors are skipped.

Run `node textarea.cjs` from `tools/reference` and `python tools/textarea.py <cli> <renderer> <engine>` from the repository root. Compare all five states with stable Chrome frames. The Gallery scenario uses `tools/preset_gallery.py --textarea`. Editing and pixel comparisons have separate results. IME composition, screen reader output and resize dragging require separate verification.

Run `node textarea.cjs --layers` to capture browser compositing reasons and delayed samples in a separate directory without replacing the reference.

## Single-line input

The [input example](../examples/input/Fields.ruvue) uses `RInput` with `v-model`, an initial `modelValue` or a parent-controlled `:modelValue` and `@update:modelValue`. Continuous typing forms one undo step. Enter keeps the value on a single line. Use `readOnly` to allow focus and selection without edits or `disabled` to skip the editor in keyboard navigation.

Supply an accessible name with `ariaLabel` or an enclosing [RField](../examples/input/Association.ruvue). The field passes size, validation state, required state and descriptions to the editor. Set `ariaDescribedBy` for additional description IDs. Use the `contentBefore` and `contentAfter` slots for units, currency and other context. The default size is `medium` and the default appearance is `outline`.

From `tools/reference`, run `node input.cjs` and `node fields.cjs`. From the root, run `python tools/input.py <cli> <renderer> <engine>` and `python tools/field_appearances.py <cli> <renderer> <engine>` with each engine. The reports under `target/input` and `target/field-appearances` distinguish layout bounds from rounded paint bounds. Use `tools/preset_gallery.py --input` for search, editing, undo, redo, Tab and disabled state. The matrix covers plain text. Other input types, IME and screen readers need separate validation.

## Field labels and feedback

Place a single `RInput` or `RTextarea` inside `RField`. The [field example](../examples/field/Fields.ruvue) shows the vertical and horizontal arrangements. The label targets the control by ID. Supply `controlId` on the field if a stable ID is needed. The description includes the validation message, then the hint, then any extra description IDs from the control. A required marker is decorative.

A message without an explicit `validationState` implies an error. Error and warning messages use the alert role. Only errors mark the editor invalid. Success and neutral messages remain descriptions. The `validationMessageIcon` slot replaces the default symbol.

Run `node field.cjs` in `tools/reference` before `python tools/field.py <cli> <renderer> <engine>`. This compares the public components to five stable browser frames per layout and exercises each label, editor and clipboard. The Gallery `--field` scenario changes a required field from error to success and back. Role and description assertions do not verify speech output.

The independent `examples/field/Validation.ruvue` example starts hidden. Its test compares focus, value, validity and description with React after opening, typing and clearing, then hides and reopens the field to verify the alert and tab order.

## Checkbox

[Binary](../examples/checkbox-field/App.ruvue) and [mixed](../examples/checkbox-field/Mixed.ruvue) examples use the public `RCheckbox` export. Bind `v-model` to a boolean and `v-model:mixed` to a separate indeterminate flag. Activating a mixed checkbox clears the flag and requests a checked value. Disabled checkboxes skip keyboard navigation. An enclosing `RField` supplies required, invalid and description state.

Run `node mixed.cjs binary` and `node mixed.cjs mixed` in `tools/reference`. From the workspace root run `python tools/checkbox_field.py <cli> <renderer> <engine> <mode>` for both modes and both engines. The tests compare the indicator and caption separately from the full frame. Tab navigation starts on a fresh page so pointer focus cannot affect the keyboard reference. The Gallery scenario uses `--checkbox` to check label activation, Space release, shared state and navigation.

## Radio groups

The [layout examples](../examples/radio-group/Groups.ruvue) bind the selected value through `v-model` on `RRadioGroup`. Give each `RRadio` a distinct `value`. A new selection emits `change` on the radio, followed by `update:modelValue` and `change` on the group. Explicit `:disabled="false"` and `:required="false"` override group defaults.

The [field example](../examples/radio-group/Fields.ruvue) demonstrates descriptions, inherited disabled state and a controlled group that rejects updates. Clicking the field label leaves the selection unchanged. Run `node radio-group.cjs` in `tools/reference`, then `python tools/radio_group.py <cli> <renderer> <engine>` at the workspace root. The Gallery scenario `--radio` checks arrow navigation past disabled options, wrapping and selection after leaving and reopening the page.

## Switch

[RSwitch](../examples/switch/Switches.ruvue) uses a boolean `v-model` that defaults to false. Set `labelPosition` to `before`, `after` (default) or `above`. The default size is `medium`. Use `small` for a compact track. Space toggles on release. The [controlled example](../examples/switch/Controlled.ruvue) rejects updates. Each activation still requests `update:modelValue` and then emits `change` with the attempted boolean.

Run `node switch.cjs`, `node switch.cjs positions` and `node switch-motion.cjs` in `tools/reference`. From the workspace root run `python tools/switch.py <cli> <renderer> <engine> <mode>` for `default` and `positions`, then `python tools/switch_motion.py <cli> <renderer> <engine>` with both `quickjs` and `v8`. Pass the new frozen reference directory to `python tools/switch_motion_pixels.py <directory>`. Use `--switch` in the Gallery tests for keyboard navigation and state retention.

Both directions use the Fluent UI React v9 Switch curve over 200 ms, shortened to 0.01 ms for reduced motion. The comparison samples five times from 0 to 200 ms. Position matches within the geometry tolerance. Color interpolation can differ by one channel level and full frames still differ. Screen reader output and RTL motion remain unverified.

## Select

[The Select example](../examples/select/App.ruvue) imports `RSelect` from `rufluent`. Pass `options` as records with a unique string `value`, a visible `label`, a boolean `disabled` and an optional `ariaLabel`. Set `v-model` to the value key. Without a binding, the selection follows the selected key across reordering. A bound select resolves its supplied value against each new list. Replacing options alone emits no change.

Arrow keys skip disabled entries. Home and End move to the first and last enabled entries. While open, navigation previews a pending choice. Escape and Tab commit it in the tested Chromium sequence. A rejected update still emits the attempted value. The field supplies the accessible name, description, required and invalid states.

Run `node select-options.cjs` in `tools/reference`. Pass the printed directory's **name** to `python tools/select_options.py <cli> <renderer> <engine> <capture-name>` from the repository root. Run both engines. Each capture has its own five-frame stability check. For behavior alone, use `--behavior` in both commands in place of a capture name. The Gallery scenario uses `--select`. The image comparison covers the four closed controls. Pixel differences remain in rounded edges, icons and disabled text. Browser popup rendering and screen reader output are outside this comparison.

## Spin button

[RSpinButton](../examples/spin-button/App.ruvue) supports decimal steps, page steps, optional bounds, keyboard editing and read-only values. Use `defaultValue` for local state. For a [controlled value](../examples/spin-button/Controlled.ruvue), bind a numeric model such as `ref<number>(2)`. Stepping requests a numeric update and emits `change`. Direct edits emit the original text through `displayChange` on Enter or blur. A controlled parent parses and accepts or rejects that text. Escape discards the draft.

Run `node spin-button.cjs` and `node spin-states.cjs` in `tools/reference`. From the root run `python tools/spin_checks.py <cli> <renderer>`, then `python tools/spin_visual.py` and `python tools/spin_states.py`. Run `python tools/spin_controlled.py <cli> <renderer> <engine>` for each engine. The Gallery test uses `--spin`.

A rejected edit restores the displayed number and its accessible value together. In Chromium, Fluent UI React can retain the rejected number in `aria-valuenow`. The comparison records this difference. Corners and arrow rasterization still differ. Held pointer repeat and screen reader announcements remain unverified.

## Tabs

Import `RTabList` and `RTab` from `rufluent`. Supply an accessible list name with `ariaLabel` and a unique string `value` and visible `label` per tab. Set `defaultSelectedValue` for local selection or bind `v-model`. A parent can reject a request by leaving its bound value unchanged. `tabSelect` reports the requested value even for repeated activation.

Arrow keys move focus. Enter or Space selects the focused tab. Enable `selectTabOnFocus` to request selection on focus. The list owns `vertical`, `size`, `disabled` and `reserveSelectedTabSpace` (on by default). Disabled tabs omit the selected state. Reserved captions stay out of the accessibility tree.

Run `node tabs.cjs` and `node tab-focus.cjs` in `tools/reference`. From the repository root run `python tools/tabs.py CLI RUVIS ENGINE` and `python tools/tab_focus.py CLI RUVIS ENGINE` for both engines. The public examples in `examples/tabs` cover manual and automatic selection. The Gallery scenario `--tabs` checks theme and language independently. Pixel comparisons remain separate from focus, event order and selection checks.

## Accordion

Import `RAccordion`, `RAccordionItem`, `RAccordionHeader` and `RAccordionPanel` from `rufluent`. Use unique string item values and assign each panel a unique `panelId` on its item. The header button references this ID through `aria-controls`. Panels keep their children mounted when collapsed.

Initialize a local list with `defaultOpenItems`. Single mode uses only the first entry. Use `v-model` for two-way updates or `:modelValue` and `@update:modelValue` to accept or reject an array. The `toggle` event carries the activated value and proposed open items. Enable `multiple` to open several panels and `collapsible` to close the last one. A locked open header remains focusable. A disabled item skips keyboard navigation.

In `tools/reference` run `node accordion.cjs`, `node accordion.cjs multiple` and `node accordion-motion.cjs`. From the root run `python tools/accordion.py CLI RUVIS ENGINE` with and without a final `multiple`, then `python tools/accordion_motion.py CLI RUVIS ENGINE`. The motion check measures sibling displacement during opening and closing, with both motion preferences. The Gallery scenario `--accordion` checks local selection, rejected updates and navigation.

## Breadcrumbs

Import `RBreadcrumb`, `RBreadcrumbItem`, `RBreadcrumbDivider` and `RBreadcrumbButton` from `rufluent`. Set `size` (small, medium or large), `rtl` and the navigation name `ariaLabel` on the root. Each item contains a button. Insert a divider between items to mark a visual boundary without adding a spoken list entry. A button with `current` identifies the current page. It can receive focus but does not emit `pressed`. Use `disabled` for items that should be skipped during Tab navigation.

Run `node breadcrumb.cjs` in `tools/reference`, then `python tools/breadcrumb.py CLI RUVIS ENGINE` at the repository root. The public consumer in `examples/breadcrumb` covers all three sizes and an RTL trail. The Gallery scenario `--breadcrumb` checks navigation, current-page activation and state retention.

## Cards

[Cards](cards.md)
