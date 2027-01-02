# Rust component parity

The [component design standard](design.md) governs native events, model updates and component-specific behavior.

The [layered audit follow-up](audit-remediation.zh-CN.md) records the renderer and host used for each targeted check, including remaining differences and newly affected pixels.

Use Fluent UI React 9.75.0 in Chrome as the reference. Test light and dark at 1x and 2x. Record five consecutive equal screenshots after fonts and animations settle. An unstable reference blocks comparison. Preserve original images and raw differences.

Before comparing a component, require each box edge to be within 1 CSS pixel, exact font size, weight and line height, and at most one 8-bit level per channel on flat fills and strokes. Within each component plus its 4 CSS pixel focus margin, allow at most 1% of pixels to differ by more than 8 levels in any RGB channel. Record the peak and exact count separately. No exemptions for missing content, focus indicators or incorrect states. Require exact interaction order, values, keyboard focus and accessible names and roles. Report failures separately from untested cases.

## Compound buttons

Run `node compound.cjs` in `tools/reference` and `python -B tools/compound.py "$CLI" "$RENDERER" "$REFERENCE"` from the root. Compare ten buttons in twenty states per theme and scale. Check accessible names, native and focusable disabled states, focus, activation order, four stroke midpoints, a top interior sample, and the common region limits. Check font metrics on the 18 separately addressable text leaves. The one-line Reset text shares its name with the button and is covered visually only. The set includes both icon positions, all five appearances, all sizes and shapes, a named secondary slot and a custom accessible name. The separate direction example covers wrapping and RTL. Actual screen-reader speech remains unverified.

### Compound button direction and wrapping

In `tools/reference` run `node compound_direction.cjs`. From the repository
root run `python -B tools/compound_direction.py "$CLI" "$RENDERER" "$REFERENCE"`.
Append `--recheck "$CAPTURE"` to rescore all four profiles without rebuilding.
The example entry is `examples/compound/src/Direction.rv`. It pairs LTR and RTL
providers, before and after icons, a long title and a long secondary line.
Use five equal Chrome captures per state. Check eight accessible names,
focus, event history, button and icon bounds, and the standard four-pixel
margin and flat probes at rest, keyboard focus, hover, press and release.
Bind decorative icons to their initial node IDs across focus changes.
Check each caption's font and height against its actual browser line count.
The history text supplies the exact activation order and is outside the
visual regions.

The CLI894 / Ruvis afee8ad directional capture with normal wrapping and start
alignment passed the box, line height, font, flat-color and activation checks.
Retain the over-limit pixels on the first wrapped English line of the RTL
title and secondary text. The last lines match. These two regions in each
of 20 frames remain strict differences in that capture.

Ruvis 77dc2eb corrected the origin of soft-wrapped RTL lines with hanging
spaces. An offline check of the two CLI894 archives against kEMJ0N reproduced
40 issues in ds3ra1jd and zero in ebn03krr. Each archive covers 320 steps
and 160 button regions. The latter has a maximum edge error of 0.0078125 CSS
px and no flat-color differences. These are historical results. They cover
neither mixed-script nor vertical writing.

## Button icons

Run `node button_icons.cjs` from `tools/reference`, then `python -B tools/compound.py "$CLI" "$RENDERER" "$REFERENCE" --icons` from the root. Exercise 15 buttons across 16 states in each theme and scale. Verify icon-only sizing on small, medium and large regular, toggle and compound buttons. Check both positions with text, accessible names, decorative SVG exclusion, tab order, pressed state, disabled activation and exact event history. Target the SVG center for pointer actions. Compare the initial icon rectangles and every button rectangle. Require a matching computed corner radius for every button in every state. Separate activation indices with commas so a click on button 13 cannot be confused with clicks on buttons 1 and 3. Keep the common pixel and flat color limits including the glyph center.

## Scalable icons

Run `node icons.cjs` from `tools/reference`, then `python -B tools/icons.py "$CLI" "$RENDERER" "$REFERENCE"` from the repository root. Use the scalable ChevronDownRegular from Microsoft Fluent System Icons (MIT, see [license](../crates/rufluent/licenses/fluent-icons.txt)). Verify four explicit sizes, inherited size, name priority and keyboard traversal. Compare all six tiles at rest, after clearing the dynamic name and fill, and after restoration. Require the cleared glyph to match the static 32px glyph exactly in each implementation, and apply the common visual limits across implementations.

## Component boundaries

Preserve Fluent UI React public component names with the R prefix and use their semantic props and children. Share layout, styles and behavior internally. A visual variation alone does not require a new implementation. The [inventory](inventory.json) maps prior exports to their public entry points and shared implementation.

The 17 named text presets forward their children to RText. Use `<RTitle1>Overview</RTitle1>` and `<RBody1Strong>Status</RBody1Strong>`. CSS classes are internal. The [consumer](../examples/typography/src/App.rv) exercises every entry point. Run `python tools/text_presets.py --check` to check the generated wrappers.

Start with Text, Button and Input. Continue through typography and media, actions and indicators, forms and selection, navigation and disclosure, overlays, data and remaining React exports. Track the previous public surface separately. Recheck each batch in a standalone consumer and the gallery. Prefer standard CSS, HTML composition, DOM events and Rust Web APIs. Resolve reusable missing semantics in Ruvue and rendering in Ruvis.

## Badge and divider checks

Run `node badges.cjs` and `node dividers.cjs` from `tools/reference`. Each prints its own reference directory under the workspace's ignored `target/rust`. From the workspace root run:

```sh
python tools/badges.py "$CLI" "$RENDERER" "$BADGES_REFERENCE"
python tools/badges.py "$CLI" "$RENDERER" "$DIVIDERS_REFERENCE" --dividers
```

The badge fixture checks 67 base examples and eight visible counters. The hidden zero must not take space. The divider fixture checks 16 separators per configuration, including four anonymous separators, 12 distinct label references, text styles, orientation and Tab behavior. Both compare against five matching browser frames and require zero changes outside the measured regions.

### Badge direction

Run `node badge_direction.cjs` from `tools/reference`. From the root run
`python -B tools/badge_direction.py "$CLI" "$RENDERER" "$BADGE_DIRECTION_REFERENCE"`.
The direction example switches its nested provider from LTR to RTL and back. The three groups inherit
the provider direction, force LTR locally, or force RTL locally. Check both icon positions with text,
and icon-only badges including tiny and extra-small. Local direction controls flex order. The provider
controls the side of the text gap.

Require five equal browser frames per state and identical initial and restored images on each side.
Compare 42 badges per state in both themes at 1x and 2x. Check the outer box, icon wrapper and mark
within 1 CSS pixel, exact typography for each label, hidden decorative marks, overlay bounds, flat
colors at four edges and the icon center, and the common pixel limit with the 4 CSS pixel margin.

Each badge or divider command batches four profiles in one native test invocation. To score a saved
matrix again, append `--recheck <capture-directory>` to the same command. Keep `--dividers` for the
divider fixture. The capture directory is the first output line of the original command. Rechecking
reads the original steps, images and initial trees without starting a host.

## Progress

Use `node progress.cjs` and `node progress-transition.cjs` from `tools/reference`. The first freezes the 3-second loop at quarter cycles, including the wrap. The second freezes a real width transition every 50ms and resets to zero. Keep their output directories separate.

```sh
python tools/progress.py "$CLI" "$RENDERER" "$PROGRESS_REFERENCE"
python tools/progress_transition.py "$CLI" "$RENDERER" "$TRANSITION_REFERENCE"
```

The transition test uses the Gallery line goal. The reference matches its 546px track width. Measure its location from the inspected box and require an unchanged box across edits. Run both tests in both motion modes, both themes and at both scales.

## Images and names

Run `node images.cjs` in `tools/reference`, then `python tools/images.py "$CLI" "$RENDERER" "$IMAGES_REFERENCE"` in the workspace. Inspect all 13 image roles at load, error and recovery. Compare each image with its 4px margin. Keep the browser's broken-image indicator in the comparison. The test checks flat RGB samples on a two-dimensional grid because the center scanline may coincide with an image boundary.

Compile `tools/initials.rs` to an executable in the ignored target directory. Pass its absolute path to `node initials.cjs` from `tools/reference` to compare initials with the installed React utility, including RTL and first-initial-only modes.

Run `node avatars.cjs` and `node fields.cjs` in `tools/reference`. Pass the resulting directories separately to `python -B tools/avatars.py "$CLI" "$RENDERER" "$AVATARS_REFERENCE"` and `python -B tools/fields.py "$CLI" "$RENDERER" "$FIELDS_REFERENCE"` from the workspace. Keep default person glyphs in avatar comparisons. For fields, click each reference label center and compare focus, value, required and invalid states, editor geometry and the Chromium accessibility tree description. Preserve the raw concatenation of referenced DOM text separately because empty validation nodes can contribute whitespace. Compare each field with a 4px margin in both orientations.

Run `node checkboxes.cjs` in `tools/reference`, then `python -B tools/checkboxes.py "$CLI" "$RENDERER" "$CHECKBOX_REFERENCE"`. Compare native input and label boxes, label targets, seven states of eleven checkboxes, four border samples and the whole control with a 4px margin. Keep the circular border and checkmark in the same visual region. Test click cancellation and the subsequent native input and change sequence separately from React callback counts.

Run `node radios.cjs` in `tools/reference` and `python -B tools/checkboxes.py "$CLI" "$RENDERER" "$RADIO_REFERENCE" --radio` in the workspace. The shared choice verifier checks group, label and input bounds, association, native state and indicator paint. Replay arrow navigation, disabled skipping, wraparound, a controlled parent accepting updates, two refused selections, the disabled group override and standalone selection. The additional browser trace distinguishes no selection from selecting an empty value.

### Switch

Run `node switches.cjs` in `tools/reference`, then `python -B tools/switches.py "$CLI" "$RENDERER" "$SWITCH_REFERENCE"` at the root. Compare both themes at 1× and 2× under normal and reduced motion. Sample forward and reverse transitions at 0, 50, 100, 150 and 200 ms. Retain the positive 0.01 ms reduced duration.

Check the thumb center and two track samples against the browser with a maximum channel difference of 1. In the union of the input, caption and root bounds expanded by 4 CSS pixels, at most 1% of pixels may differ by more than 8 channel levels. Report sample and region failures separately.

Run `python -B tools/switch_regions.py "$SWITCH_OUTPUT" "$SWITCH_REFERENCE"` with the native report directory and its matching browser capture. The generated `regions.json` partitions pixels over 8 channel levels into the track, caption and remaining area for each switch. These counts are diagnostic only. The full-region gate still applies.

### Select

Capture `node selects.cjs` in `tools/reference`. Run `python -B tools/selects.py "$CLI" "$RENDERER" "$SELECT_REFERENCE"` at the workspace root. The closed control uses the same 4 CSS pixel expansion, 1% regional budget and channel threshold of 8 as Switch. Require each edge within 1 CSS pixel. Check all eleven controls after each key, including the empty option, Home and End, disabled skipping and repeated controlled rejection.

The browser records native events during capture followed by the React callback. The component example observes the bubbling events outside the select and the update request at the target. Compare the attempted values at these distinct observation points. The separate popup sequence checks disabled options, selection by pointer, Escape and focus restoration. Operating system popup rendering is outside this comparison.

### SpinButton

Run `node spins.cjs` and `node spins.cjs --ax` separately in `tools/reference`. Accessibility inspection can affect browser compositing. Preserve unstable capture attempts. Run `python -B tools/spins.py "$CLI" "$RENDERER" "$SPIN_REFERENCE" "$SPIN_AX"` from the workspace. The two browser runs must agree on input and button geometry, values, focus and callback traces. Use the same 1 CSS pixel edge tolerance and expanded region threshold as Select.

Compare the numeric ARIA attribute separately from the editor text and retain the browser accessibility tree. In the cancellation case, entering 9 and pressing Escape restores the committed 1.75. The reference can retain 9 in the DOM while exposing the upper bound 5 and text 1.75 to accessibility clients. Rufluent exposes the restored value. The numeric comparison remains a reported difference.

#### Press and hold

Run `node spin_hold.cjs` and `node spin_hold.cjs --pointer-clock` from `tools/reference`. The first uses Chrome virtual time. The second uses Playwright's clock and adds a pointer move while pressed. Both captures must agree at all common samples. In the workspace, run `python -B tools/spin_hold.py "$CLI" "$RENDERER" "$TIMERS" "$POINTER"` and repeat with `--release` for the static Rust host.

Check both directions, acceleration, release, leaving the button, disabled and read-only states, hitting a limit and rejected updates. Require exact displayed and accessible values. Compare callback histories separately. The React fixture can repeat requests for the maximum after release and continue a rejected series on a later press. Rufluent stops at the limit. Later pointer presses now continue the rejected series. Keep the remaining limit difference in the strict report.

### Slider

Run `node sliders.cjs` from `tools/reference` and pass the capture directory to `python -B tools/sliders.py "$CLI" "$RENDERER" "$REFERENCE"`. Check all 33 snapshots in light and dark at 1x and 2x. Require exact names, roles, orientation, disabled and focus states, numeric bounds and current value. Each input edge must match within one logical pixel. Compare ten frames per configuration, using each root plus four logical pixels. At most 1% of each region may differ by more than eight levels in any channel. Require five identical reference frames before comparison.

Compare model requests separately from the original input and change events. Chrome records native input at document capture, before React requests the value. Rufluent observes native input after the target handler, at component root bubble. Compare values and counts at each step, preserving these observation points. Dragging must notify on movement and commit on release. A rejected key step must request the same value again and commit the restored value.

Run `python -B tools/slider_ticks.py "$REFERENCE" "$NATIVE"` separately. Compare the exact physical pixel positions of step marks on the rail centerline on both axes in all 40 images. Switch from fine to coarse steps and back, including a keyboard action per axis while coarse. Exclude the rounded ends and the thumb plus one logical pixel. Also require the five sliders without a step attribute to have no marks. These narrow marks can disappear without exhausting the region budget. Both checks must pass for full visual acceptance.

A regression replay (sliders-3vavakfm) found 12 extra keyboard rings
in retry, step-Volume and step-Gain. Repeating G4kB2D as ObZmTl gave
40 identical Chromium images. At those three points Chrome matched
`:focus-visible` but Fluent's focus-within flag was absent. Capture
Tab and non-editing keys at document level, remember navigation mode
on focus, and clear the ring on blur or mouse down. Range adjustment
alone does not enter navigation mode. The isolated slider421 replay
with Ruvis fc93b9e passed 4 x 310 steps, including the tick checks.
Three mount and removal cycles also passed in each independent host.
This component-local flag starts at mount. Keyboard navigation before
mount and inherited contenteditable state remain unverified.

### Link

Capture `node links.cjs` in `tools/reference`. Run `python -B tools/links.py "$CLI" "$RENDERER" "$REFERENCE"` from the workspace. Check the native anchor and button tags, href presence, disabled state and keyboard focus throughout 35 snapshots. Verify that Space activates only buttons and that disabled links and buttons suppress activation, including when focusable. All enabled handlers cancel navigation. Check the original click and current target, with the five activations in order. Apply the standard geometry and regional pixel limits to each of the ten controls. Keep double-underline focus and pointer behavior distinct from the resting appearance.

### PresenceBadge

From `tools/reference` run `node presence_icons.cjs --check` and `node presence.cjs`. Run `python -B tools/presence_paths.py "$REFERENCE"` to compare the Rust name, viewBox and path selection functions with all 96 React combinations, the default badge and Morgan in each frame. Verify the custom slot reference separately. The regional test runs this check automatically and compares the rendered default and dynamic badges with matching static tiles in both hosts. This check isolates source selection from rendering. Then run `python -B tools/presence.py "$CLI" "$RENDERER" "$REFERENCE"`. Check 8 statuses at 6 sizes with and without the out-of-office flag. Add default, custom name and custom icon samples. Require exact accessible names and Image roles, unchanged keyboard traversal, and the updated and restored size for Morgan. Compare all 99 regions at rest, after Space and after Enter. Apply the standard pixel limit and separately check flat 3-by-3 reference interiors. If no such interior exists, report the sample count as zero.

### Button and toolbar icon direction

Run `node icon_direction.cjs` from `tools/reference`. From the workspace root, run
`python -B tools/icon_direction.py "$CLI" git "$REFERENCE"` with the matching CLI
and browser capture. Append `--recheck "$CAPTURE"` to rescore the recorded four
profiles without rebuilding the host.

Check the provider's LTR → RTL → LTR sequence in three columns that inherit
direction or set LTR or RTL locally. Each has 13 buttons covering leading and
trailing icons, sizes, disabled, icon-only, text-only and vertical toolbar cases.
Compare button and SVG edges, text ranges, explicit accessible names, disabled
states and text font size, weight and line height. Apply the common edge, flat
color and pixel limits to every row. Include the viewport, five identical
browser frames per state and exact restoration on each side. Preserve the
original differences even when the text origin differs by less than one pixel.

The 1× RTL recheck covered the ten previously failing Print, Save and Find
regions across both themes. The local development build of Ruvue based on
`4aeeb94` with Ruvis `3bde6be2` passed all ten. The maximum channel
difference was one. All 30 boxes met the edge tolerance.

### Wrapped toolbar commands

Capture `node split_direction.cjs --toolbar` from `tools/reference`. Run
`python -B tools/split_direction.py "$CLI" git "$REFERENCE" --toolbar`
from the root. Use `toolbar_wrapping` for offline group review.

The [toolbar example](../examples/toolbars/src/Wrapping.rv) compares
nine commands per column, including Hebrew and Arabic captions,
Latin text, mixed digits and a disabled command. Test both themes at
1× and 2× with the same provider and local direction changes as above.
Seven long captions must wrap to two lines inside a 200 CSS px button.
Two short captions keep their natural width. A stacked icon uses a
20 px slot even when its SVG is taller. Check both rectangles and
preserve the vertical order in RTL. A trailing icon belongs below the
text in the stacked layout. Apply the existing four-pixel margin and
pixel budget to each line and SVG as well as the whole button.

The first eight-command run found 252 single-line overflows and
36 misplaced trailing icons. After wrapping and ordering were corrected,
108 stacked text boxes still shrank to the longest rendered line.
Twenty-six Hebrew line crops exceeded the pixel budget. Using the
caption's preferred width capped at the available space resolved both
issues and preserved the short stacked command added as a control.

On Ruvue `2f861a4` and Ruvis `5efd91d`, the final four profiles
passed 1,116 regions in 12 frames. All 1,080 layout boxes matched
exactly, including 216 icon slots and 216 SVGs. No viewport pixel
exceeded eight channel levels. All three edits after the first
capture reused the same executable. These samples cover button layout
and restoration. Toolbar keyboard navigation is tested separately.

### Menu buttons

Run `node menu_buttons.cjs` in `tools/reference`, then `python -B tools/compound.py "$CLI" "$RENDERER" "$REFERENCE" --menu` at the root. Compare seven triggers in ten states with five stable browser frames per state. Require exact accessible names, expanded and disabled states, focus and event order. Compare the eight initial SVG rectangles and every button rectangle within one CSS pixel. Apply the shared button crop and flat color thresholds. The Gallery uses an inline action to exercise controlled disclosure. Popup menu navigation needs separate coverage.

### Split buttons

Run `node split_buttons.cjs` from `tools/reference`, then `python -B tools/compound.py "$CLI" "$RENDERER" "$REFERENCE" --split` from the root. Each of the four configurations compares ten pairs in fifteen states. Check both targets, initial SVG rectangles, focus, disabled behavior, menu expansion and exact action order. Use the common button geometry, per-region pixel and flat-color thresholds on each half, including the seam. Verify two separate generated name references and an explicit menu name in `Names.rv`. The suite replays both scenarios to check reverse Tab navigation and the original click type, flags and current target on keyboard and pointer activation.

#### Split button direction

Run `node split_direction.cjs` from `tools/reference`, then run `python -B tools/split_direction.py "$CLI" git "$REFERENCE"` from the workspace root with the matching CLI and reference directory. Append `--recheck "$CAPTURE"` to score a saved matrix without launching a host.

Check 12 variants in three columns that follow the provider or force LTR or RTL. The provider determines the joined corners, seam and icon margin. Local direction determines flex order. The Rust example switches between separately mounted providers to isolate layout from dynamic provider updates. It does not test focus continuity across that switch.

Use light and dark themes at 1× and 2×. Compare LTR, RTL and restored LTR at each setting. Check both button names and disabled states. Allow at most 1 CSS pixel per button or icon edge. At most 1% of the viewport and of each half expanded by 4 CSS pixels may differ by more than 8 in any RGB channel. Check the five interior and border samples per half within one channel level. Require five identical browser frames per state and byte-identical initial and restored native screenshots.

#### Constrained split buttons and standalone primary actions

From `tools/reference`, capture the split and standalone columns with
`node split_direction.cjs --wrapping` and `node split_direction.cjs --primary`.
From the root, run `python -B tools/split_direction.py "$CLI" git "$REFERENCE"`
with the corresponding flag. Use `split_wrapping` and `button_wrapping`
together in the offline review.

The [split sample](../examples/split-buttons/src/Wrapping.rv) lets each
pair size itself within a 224 CSS px column. The [standalone sample](../examples/buttons/src/Wrapping.rv)
gives each long action 200 CSS px. Both retain the intrinsic width of a
short Arabic label. Exercise the local direction independently of provider
direction, including a trailing icon on a mixed Arabic and Latin label.
The split example uses separately mounted providers as above. The
standalone example changes the direction on the same provider.

Require two lines on each long label. Use the measured primary button
borders, padding and icon margin box to derive its caption column.
Each line center must match that column within 1/64 CSS px in Chrome.
Check the native column and both button halves with the edge tolerances
above. Score every line, icon and menu arrow separately using the same
four CSS px margin and 1% pixel budget as the enclosing button.

On Ruvue `2f861a4` and Ruvis `5efd91d`, all 216 long split actions
initially overflowed the column, reaching 323.6875 CSS px. Allowing the
caption to wrap fixed standalone actions. The pair also needed a maximum
width of 100% to constrain its own flex layout. All long pairs then fit
the 224 px column, and the 36 short pairs kept their 120 px width.

Grouped review passed 864 standalone and 1,368 split regions in 24 frames.
The 648 standalone boxes matched exactly. The largest difference across
the 1,152 split boxes was below 0.006 CSS px. In the split sample 18
second-line Hebrew crops differed above eight levels within the 1% budget.
The 1,324 pixels above eight across all split frames remain in the report.
The dynamic split provider still hits Ruvue's 8,192-entry style limit
(`RV9001`). The mounted-provider comparison does not cover that path.

### Menus

Run `node menus.cjs` in `tools/reference`, then `python -B tools/menus.py "$CLI" "$RENDERER" "$REFERENCE"` at the root. Compare 22 settled states per configuration. Check the trigger, adjacent button, menu and four items, including keyboard opening, disabled focus, wrap, Escape, selection, outside click and Tab exit. Compare command history at each step. Record Chrome's `:focus-visible` and Fluent's `data-fui-focus-visible` separately. After Enter on disabled Paste and pointer selection of Delete, Actions regains focus with the first flag set and the second cleared. Verify that no keyboard ring is painted. The shared button CSS uses the host's `:input-modality(keyboard)` extension for this distinction. Replay the pointer coordinates as move, down and up so a disabled hit can be tested without requiring an activation. Include the divider, focus rings and shadow in the popup crop. Apply the same geometry, color and region limits. The reduced-motion reference covers settled states only. Use `--details` for command slots and `--choice-details` for checkbox and radio slots. Apply the same region limit separately to each checkmark, icon, caption and trailing hint, including reserved columns. Check accessible names independently with `ItemNames.rv`. Pass `--groups` to both commands to compare two named groups, their 32px headers, contiguous items, the divider and keyboard focus across group boundaries. Include the title and focus ring in each group crop. Check the title separately from the top of the group to its first command with the same region limit. The group tree probe checks distinct IDs for duplicate titles, no relation for an absent header, and a valid reference to a mounted empty header. Pass `--choices` to both commands to check 17 states for controlled menu items. Compare checkbox and radio roles, checked state, focus, activation history, persistence and dismissal. Both fixtures use named groups and report the selected values in order. The same command replays `examples/menus/controlled.json` against `Controlled.rv` in each theme and scale to check rejected changes and nested groups with identical names.

Run `node menu_motion.cjs` and `python -B tools/menu_motion.py "$CLI" "$RENDERER" "$REFERENCE"` to sample the actual presentation animations on opening, entering a submenu and reopening it. Freeze animations and require five identical frames per time point. Sample 0/50/100/200/300/400 ms with normal motion and 0/1 ms with reduced motion. Verify the focused item, compare all four enclosing physical bounds exactly and apply the existing menu pixel and flat-color criteria to each panel. Endpoints and intermediate frames are reported separately by time.

For nested keyboard navigation, add `--nested` to both menu commands. Compare the outer and inner popup crops separately, including shadow overlap. Verify focus, command history, child expansion and dismissal on Right, Left, Enter and Escape. For hover timing run `node menu_hover.cjs` and `python -B tools/menu_search.py "$CLI" "$RENDERER" "$REFERENCE" --hover`. The virtual clock is installed before loading React. Test cancellation, both 499 to 500 ms boundaries, pointer transfer into the panel and preservation of focus on a sibling at close.

Run `node menu_search.cjs` in `tools/reference`, then `python -B tools/menu_search.py "$CLI" "$RENDERER" "$REFERENCE"` with its output directory. Require exact focus, open state and command history after each of 16 keys in all four configurations. Cover repeated letters, case, wrap, unmatched keys, disabled commands and a caption distinct from its accessible name.

## Feedback themes

From `tools/reference`, run `node feedback_themes.cjs` with Fluent React 9.75.0 and Chrome 159. Use the printed directory for `python -B tools/feedback_themes.py CLI RENDERER REFERENCE` from the repository root. The Rust entry is `examples/themes/src/Feedback.rv`. A nested light provider keeps the button and one progress bar on the standard palette throughout both live switches. The other bars, skeletons and spinners use the enclosing palette. The final capture samples the moving wave at 1500 ms.

Verify five matching browser captures per state. Check geometry within 1 CSS px and compare each component, its 4 CSS px margin and the full window. At most 1% of each area may differ by more than 8 in any RGB channel. Flat samples allow 1 level. Keep the original spinner, skeleton and progress clocks as separate checks. Each tool accepts `--recheck DIRECTORY` for offline scoring of its own matrix.

## Spinner

Capture `node spinners.cjs` in the reference directory and run `python -B tools/spinners.py CLI RENDERER REFERENCE`. Freeze five stable frames per timestamp at quarter turns including wraparound (1500ms normal and 1800ms reduced). For diagonal rotations pass `--intermediate` to both scripts. Sample odd eighths of the cycle rounded to the nearest millisecond and retain the same crop limits. Check both themes and scales, all eight sizes, primary and inverted. Require indeterminate progress semantics and the visible label as the accessible name. Limit root edge error to 1 CSS px. Test the unrotated ring square and label rectangle separately. At most 1% of each crop may exceed 8 RGB levels per channel. Outside those crops permit a maximum difference of 1 level. Keep per-frame failures. Run `node spinner_delay.cjs` to verify the 249/250ms boundary, cancellation, remount and Tab order with the Chrome clock. Replay `examples/spinners/delay.json` against `Delay.rv` for the same interactions.

## Skeletons

Capture five stable samples per frame with `node skeletons.cjs` in `tools/reference`. From the repository root run `python -B tools/skeletons.py CLI RENDERER REFERENCE` with the resulting directory. Four progress groups and eight decorative items exercise defaults, overrides and nesting. The independent Rust consumer checks the semantic tree before comparing the animation frames.

Compare each placeholder separately at 1x and 2x in both themes and motion preferences. Require at most 1 logical pixel per box edge, at most 1% of each crop above 8 RGB channel error, outside peak at most 1, and exact progressbar names, busy states and absent range values. Sample wave and pulse at 0, 250, 500, 750, 1500, 2250 and 3000 ms, reduced motion after 1 and 3000 ms.

The 24px pulse circle has a known exterior discrepancy. Chrome paints two pixels immediately left of the box at full opacity. The software renderer clips to the box. At 1x these are (15,163) and (15,164), at 2x (31,327) and (31,328). The exterior check still reports errors above 1.

## Breadcrumbs

Check each button and divider separately across both themes at 1x and 2x. Require each logical edge within 1px and at most 1% of each region above 8 RGB channel difference. Require matching navigation names, list structure, current pages, focus and activations.

Run `node breadcrumbs.cjs` and `node crumb_arrows.cjs` under `tools/reference`, then `python -B tools/breadcrumbs.py CLI RENDERER REFERENCE ARROWS` from the workspace root. Supply the two output directories in the same order. The Tab matrix captures 23 states with five stable samples per state. Arrow navigation separately checks the browser focus target after each of 14 keys.

Use matching flags on the browser and native scripts. Run the default, `--rtl`, `--links`, `--links --rtl` and `--mixed` variants. The arrow recording needs only `--rtl` when the tested direction is RTL. Check the same regional thresholds for each variant. Read control roles from Chrome’s accessibility tree even when the DOM omits an explicit role. Link trails have 20 states because inactive anchors leave the Tab sequence. Check tag, address, role, current page, disabled state, focus and exact activation history. Examples prevent URL navigation. Run `node crumb_activation.cjs` for the Chrome baseline. Use `examples/breadcrumbs/src/Activation.rv` with `examples/breadcrumbs/activation.json` to check Space down/up, capture cancellation and three component listener forms.

## Tabs

Compare Fluent UI React 9.75.0 in light and dark at 1x and 2x with reduced motion. Require five identical browser samples per state. Each tab edge may differ by at most one CSS pixel. At most 1% of each tab crop may differ by more than 8 in any RGB channel. Apply the same threshold separately to each focused tab including a four CSS pixel margin for its outer shadow. Names, selection including omission, disabled state, focus and selection request order must match exactly. For icon tabs, check each SVG edge within one CSS pixel, require the center color to match within one channel level, and apply the same pixel budget to the icon crop. For pointer hover, down and up, require a maximum channel delta of one at the center of each targeted indicator. Exercise return focus after leaving a list without selecting the focused tab, after committing a new selection and after a parent rejects a request.

Run `node tabs.cjs`, `node tabs.cjs --reentry` and `node tabs.cjs --pointer` in `tools/reference`. Replay each directory with `python -B tools/tabs.py CLI RENDERER REFERENCE`. Each replay also runs the 18-step two-way binding scenario in `examples/tabs/models.json`.

The transparent text-tab matrix covers small and medium horizontal lists and a large vertical list. It checks explicit activation, selection on focus, disabled omission, controlled rejection, circular navigation and selection on return. Across 192 frames, all 1,728 tab boxes matched exactly and 1,205 crops were RGB-identical. All 60 pointer indicator samples matched. The largest channel delta was 62 at the former Home indicator edge in the 1x pointer sequence. These results cover reduced motion. Repeat each command with `--icons` to include icon-only and mixed tabs. Of the 1,728 icon-tab crops, 1,196 were RGB-identical. All 108 initial SVG boxes in the three icon runs matched. Across 1,728 icon samples, all center colors matched and no crop contained any channel delta above 8. Other appearances and physical screen reader behavior remain outside these matrices.

Use `--appearances` with the keyboard and pointer captures to check subtle-circular, filled-circular and subtle lists with icons. Keep the tab, focus and icon crop limits. Check a flat interior background point on each tab within one channel level.

The appearance fixture pairs small horizontal tabs with `subtle-circular`, medium horizontal tabs with `filled-circular`, and large vertical tabs with `subtle`. Across the 128 reduced-motion frames, all 1,152 tab boxes and the 72 initial icon boxes matched. Background and icon center samples matched throughout. Of 1,152 tab crops, 782 were RGB-identical. The largest channel difference was 10 for keyboard navigation and 1 for pointer interaction. These cases do not cover every size and orientation for each appearance.

### Tab indicator motion

Use `node tab_motion.cjs` under `tools/reference` to capture horizontal and vertical selection in both directions. Run `python -B tools/tab_motion.py CLI RENDERER REFERENCE` on that output. The motion fixture accepts the vertical selection, while the main fixture deliberately rejects it. Pause the browser transition itself and sample at 0, 50, 100, 150, 225 and 300ms. Require five identical browser frames at each point. Compare the moving indicator strip across the full list with the same channel tolerance of 8 and maximum 1% over budget. Require positional error at most 1 CSS pixel along the movement axis. Preserve failed frames and keep reduced motion separate.

The 96 motion samples passed the strip budget and the largest end-position error was one CSS pixel. The verifier also reports pixels above 8 in the adjacent one CSS pixel band as `outsideOver`. In the current run, 13 frames had such differences, with up to 68 adjacent pixels per frame. For example, the Home to Files transition at 0ms in light mode at 1x had RGB (197, 216, 233) in Chrome at (30, 48) and white in the native image. Full-frame equality remains unverified.

## Accordion

Run `node accordion.cjs` in tools/reference and replay with `python -B tools/accordion.py CLI RENDERER REFERENCE`. At reduced motion capture five stable Chrome frames per state. Require exact button names, expanded state, disabled state, focus, visible panel text and ordered requests. Compare each header and each open panel within 1 CSS px per edge. For each crop allow at most 1% of pixels with maximum RGB channel error above 8. Include a separate 4px expanded crop for keyboard focus. Preserve failures and report animation separately.

The keyboard and pointer sequence covers 13 settled states per configuration. Compare seven buttons against the Chrome accessibility tree in each state. The four configurations passed 263 steps each, with zero edge error for all 364 header and 120 open panel boxes. Of 484 crops, 91 were RGB-identical. The largest individual channel difference was 78. Rotated chevrons and panel text retain rasterization differences. The separate 30-step `examples/accordion/lifecycle.json` scenario checks native click cancellation, parent updates, nested ownership, Tab exclusion during collapse, content reset and reversal after 50ms. The settled-state gate does not establish transition fidelity.

Capture `node accordion_motion.cjs` separately. Pause the actual panel effects and arrow transition at 0, 1, 50, 100, 150 and 200ms in both directions. Run `python -B tools/accordion_motion.py CLI RENDERER REFERENCE` with both motion preferences. Require the following header's top edge within 1 CSS px, exact expanded state and visible content at the settled endpoints. Compare the header and the 20px disclosure band separately at the same 1% and 8-level limits. Record arrow pixels independently. The reference reduces the panel to 1ms but retains the 200ms arrow transition.

The eight motion configurations passed 50 steps each. The 96 frames had a maximum following-header edge delta of 0.015381 CSS px. The header and panel band passed the original crop limits. Individual channel deltas reached 130 on the rotating arrow and 131 in the band. This test covers one 20px body and does not establish pixel identity or continuous reflow for changing slot content.

## Joint acceptance and grouped rechecks

Rufluent checks component styling, layout and calls at the public boundary.
Track shared event routing and composition in Ruvue, and native painting and
accessibility projection in Ruvis. Keep the original scenarios, assertions
and failures open when ownership changes. Record the upstream revision and
its verification before repeating an affected group in Rufluent. Recheck
saved captures together when the inputs and dependencies are unchanged.
A historical pass cannot certify a changed dependency.

The outstanding 334-route matrix had 270 passes at handoff. Ruvue took the
four SpinButton hold profiles and the 600 ms limit case alongside 36 IME
routes. Ruvis took the dark 1× AvatarGroup and both 1× Swatches profiles
alongside 20 numeric projection routes. Keep the default browser raster
settings and check that repeat requests stop on release or cancellation.

## Toast and message bar direction

Run `node notice_direction.cjs` in `tools/reference`. Use the printed
directory as `$NOTICE_REFERENCE` and run the following from the workspace root.

```sh
python -B tools/notice_direction.py "$CLI" "$RENDERER" "$NOTICE_REFERENCE"
```

Append `--recheck "$NATIVE_CAPTURE"` to rescore all four saved profiles.
The fixture in `examples/toast/src/Direction.rv` flips the provider from
LTR to RTL and back. Its columns inherit direction, force LTR or force RTL.
Local direction determines grid order. Explicit provider direction determines
physical padding and icon margins. Without an explicit provider direction,
message bars use the local direction for spacing.

Compare four toasts and five message bars per column against React 9.75.0.
Capture both themes at 1× and 2×, waiting 350 ms per state. Require five
identical browser captures and exact native restoration. Check outer boxes,
icons, body and action slots, footer and buttons within 1 CSS px. In each
region with a 4 CSS px margin and across each viewport, at most 1% of pixels
may differ by more than 8 in any RGB channel. Flat samples allow 1 level.

## Breadcrumbs, tab lists and accordion direction

Run `node way_direction.cjs` in `tools/reference`. From the workspace root, run
`python -B tools/way_direction.py "$CLI" "$RENDERER" "$WAY_REFERENCE"`
with the printed Chrome capture directory. Append `--recheck "$NATIVE_CAPTURE"`
to score the four saved profiles together without running the CLI.

The `examples/tabs/src/Direction.rv` fixture switches a nested provider from
LTR to RTL and back. The three columns inherit the provider direction or
set a local LTR or RTL direction. Compare physical icon margins, breadcrumb
dividers, tab selection bars and accordion chevrons with React 9.75.0.
The icon in a trailing-chevron header stays next to the caption. The
asymmetric square tests placement without assuming that slotted icons mirror.
Tab navigation filters disabled buttons using their DOM state.

Capture light and dark at 1× and 2×, with 350 ms for the initial panels
and each direction change to settle. Require five identical Chrome
captures per state and exact restoration of the initial native screenshot.
Check labels, roles, link targets, current page, selected tabs and expanded
headers. Each of the 864 control regions includes a 4 CSS px margin.
Allow 1 CSS px per checked edge of controls, SVG boxes and selected
indicators. For DOM text ranges compare horizontal edges, or the leading
edge in accordion headers where the caption can stretch. Allow 1 channel
level at flat probes and at most 1% of pixels with any RGB channel error
above 8 in each region and across the viewport. Preserve failures in
`report.json` and return a nonzero exit status.

## Menu direction and split actions

Use the last targeted result for each group. Earlier counts below describe
individual captures. Some checks cover both a text line and its enclosing row,
so adding the counts would double-count failures.

| RTL menu check | Last measured result | Evidence |
| --- | --- | --- |
| Mixed text, split and checkmark captions | All 58, 12 and 10 affected regions passed | [Direction groups](#grouped-menu-direction-results) |
| Selectable items and wrapped shortcuts | 190 and 88 flagged regions cleared | [Wrapped labels](#wrapped-labels-in-open-menus) |
| Main and nested panels with opposing directions | 208 and 336 flagged regions cleared | [Popup review](#wrapped-labels-in-open-menus) |
| Nested triggers with an icon | All 64 panel boxes matched and 632 regions cleared | [Trigger placement](#nested-triggers-with-icons-and-a-wrapped-caption) |
| Two-line multilingual shortcuts | 720 boxes matched and 792 text lines peaked at one channel level | [Shortcut review](#two-line-shortcuts-beside-bidirectional-menu-captions) |
| Multilingual submenu focus | All 368 flagged regions cleared after raising only the outline | [Submenu review](#multilingual-text-inside-a-submenu) |
| Root menu motion | All 1,280 pixel checks passed. Keep 64 settled F2 paint bounds in the strict report. Logical bounds matched. | [Root panel review](#root-menu-above-and-below-its-trigger) |
| Direct submenu opening above the trigger | All 2,560 regions passed the pixel limits. The 64 settled F4 paint edges remain in the report. | [Submenu collision](#opening-a-multilingual-submenu-above-its-trigger) |
| Resizing during submenu entry | All 1,760 logical boxes and 3,520 pixel regions passed. Keep 248 moving and 64 settled paint edges. | [Submenu comparison](#resizing-during-submenu-entry) |
| Resizing during root menu entry | All 1,280 logical boxes and 2,304 regions passed. Keep 64 settled F2 paint edges. | [Root comparison](#resizing-during-root-menu-entry) |
| Root menus at viewport corners | All four placements matched. All 2,304 regions passed. Keep 64 settled F2 paint edges. | [Corner comparison](#root-menu-alignment-near-viewport-corners) |

The skipped switch track declaration remains a separate Ruvue CSS issue.
Keep the same thresholds when a downstream fix is ready. Review only the
affected group and its recorded controls.

### Menu direction fixture

Run `node menu_direction.cjs` in `tools/reference`. Use its output folder as the
React reference. From the workspace root, run
`python -B tools/menu_direction.py "$CLI" "$RENDERER" "$MENU_DIRECTION_REFERENCE"`.
Append `--recheck "$NATIVE_CAPTURE"` to rescore all four profiles offline.
The command exits nonzero for any remaining difference above threshold.

The example switches a nested Fluent provider from LTR to RTL and back.
Three columns inherit its direction or explicitly use LTR or RTL. Each has
seven buttons and thirteen menu items. Local direction sets flex order.
The provider sets the physical icon gaps, caption alignment, default
submenu chevron, switch position and split action padding. The chevron
transform is scoped to the built-in SVG. The square slot fixture checks
placement and size only.

Use light and dark at 1× and 2×. Require five equal Chrome captures per
state, with up to five retries of an unstable profile. Require native
restoration to the original pixels. Check roles, labels, link target,
disabled and checked states against the fixture. Allow 1 CSS px per edge
of controls, visible parts and button labels. Use the transformed switch
thumb bounds. Sample each row at its horizontal center 2 CSS px below the
top, allowing one level per RGB channel. Score the viewport and each row
with a 4 CSS px margin. At most 1% of pixels may differ by more than eight
levels in any channel.

The 720 row comparisons against Fluent UI React 9.75.0 retained 24 pixel
failures in the Actions and Custom captions under local RTL. All 2,808 box
comparisons, flat probes and viewport checks passed. Keep the text results
separate from the interaction and layout checks.

A targeted recheck with the local Ruvue development build based on
`4aeeb94` and Ruvis `3bde6be2` passed all 24 affected regions. These
were eight Actions captions at 1× and sixteen Custom captions at 1×
and 2× across both themes. All 96 box comparisons stayed within 1 CSS px.
The largest channel difference was 4 and all flat probes matched.
The recheck covered only the original failures.

### Menu captions at constrained widths

Run `node menu_direction.cjs --wrapping` from `tools/reference` and then
`python -B tools/menu_direction.py "$CLI" git "$REFERENCE" --wrapping`
from the workspace root. For a stored capture, use the `menu_wrapping`
suite in `tools/visual_recheck.py`.

`Wrapping.rv` gives each menu 226 CSS px. Five of eight headlines wrap
to two lines. Compare all three columns as the provider changes from LTR
to RTL and back. A shortcut or submenu indicator starts beside the first
line when only the headline wraps. When the item has a `subText` slot,
the indicator or shortcut centers alongside the full caption. Include
a disabled action, a link and a short single-line control. Apply the same
edge, fill, pixel, stability and restoration checks as above.

The development capture using Ruvue `d5bc940` with its local changes and
Ruvis `f2e245c` passed all 288 row comparisons. All 1,080 boxes matched.
In 84 rows some pixels differed by more than eight levels, within the
1% allowance. The clean Ruvue commit rejected the bound `data-menu-persist`
attribute with `RV9001` before rendering. Keep this capture separate from
acceptance on the committed toolchain and from the targeted menu button
recheck above.

### Menu indicator direction, sizing and alignment

Run `node menu_direction.cjs --indicators` in `tools/reference`, then use
`python -B tools/menu_direction.py "$CLI" git "$REFERENCE" --indicators`
in the workspace root. The offline suite is `menu_indicators`.

Compare the same three direction columns at 226 CSS px with light and dark
themes at 1× and 2×. Ten rows per column include fixed 12px and 1em
asymmetric SVGs, leading icons, long titles, subtext, a shortcut, a disabled
item, closed triggers and a plain item. The default trigger arrow follows
the provider. Local direction determines slot order. Custom glyphs retain
their orientation and center inside a 20px slot. Compare both the slot
and the glyph edges. Apply the same 4px margin and 1% pixel limit to each
indicator and to the row independently. A row can pass with a reversed
arrow, so either threshold violation fails the check.

On the local Ruvue development build paired with Ruvis `f2e245c`, all 360
rows and 1,656 boxes passed after the fix. The additional indicator crops
retained 72 of 324 differences above threshold. They were confined to the
edges of a 12-unit SVG rendered at 20px.
The 12px markers and both built-in trigger arrows passed in all directions.
These checks cover closed menus and do not establish interaction parity.

The targeted run on Ruvue `2cd9209` and Ruvis `2ca51f0` reused the
same 12 Chrome frames and all 684 original regions. Standalone menu items
now declare the subtitle marker alongside the split divider, so this
example builds without a split group. All 1,656 boxes matched exactly.
The 72 previously flagged glyphs had a maximum channel difference of 1.
The two built-in arrow rows each had 42 pixels above 8 across the run,
within the original per-region limits. No region failed.

### Grouped menus with reserved columns

From `tools/reference`, run `node menu_direction.cjs --sections`. From the
workspace root use `python -B tools/menu_direction.py "$CLI" git "$REFERENCE" --sections`.
Use `--recheck "$CAPTURE"` to rescore saved images. The grouped offline suite
is `menu_sections`. One native matrix covers both themes and both pixel ratios.

With icons and checkmarks enabled, switch LTR → RTL → LTR across inherited,
local LTR and local RTL columns. Compare two labelled groups, their headers,
the divider, four commands and six checkable items per column. Header text
starts 8 CSS px from the local inline start. Its anonymous line box uses the
DOM text range's horizontal edges and the computed line height centered in
the header. Caption alignment follows the provider. Check empty icon and mark
boxes, the visible check glyphs and the transformed switch thumbs. The switch
uses its trailing track instead of a leading mark. The reference link uses
a shortcut. React 9.75.0 MenuItemLinkSlots omits subText, so the subtitle
fixture uses a regular command. This comparison does not establish parity
for a custom subtitle on a link.

Apply the same 1 CSS px edge, 1 channel level flat sample and 1% pixel
thresholds as for menu direction. Check each text range and the submenu
chevron independently, with the same 4 CSS px margin. Retain the whole
row and viewport checks, five stable browser samples per frame and exact
restoration of the initial native frame.

On the local Ruvue development build based on `e7122fb` with Ruvis
`4ddfe0a`, all 2,268 boxes matched and all 1,260 regions passed. The
756 text crops differed by at most one channel level. Across the 12 frames,
42 pixels exceeded eight levels, all inside the 36 chevron crops. This
covers a resting menu list. Open popovers and interactions have separate
checks.

### Mixed-direction menu group headings

Run `node menu_direction.cjs --headings` in `tools/reference`, followed by
`python -B tools/menu_direction.py "$CLI" git "$REFERENCE" --headings`
from the repository root. The offline suite name is `menu_headings`.

[Headings.rv](../examples/menus/src/Headings.rv) places the same groups
in inherited, LTR and RTL columns. Reverse the provider twice. At 260 CSS px,
the two short titles use their intrinsic widths and sit 8 px from the local
start edge. The two longer titles use the 244 px inside the padding. Both
lines align to the provider, including when the local direction differs.
Center the 40 px block of text in the 32 px heading. Preserve the space
before each parenthesis and check the group name against the rendered title.

Measure the header, its text box, and the command, caption and subtitle
boxes. Merge overlapping bidi fragments on each line. Score the rows and
each line at their original coordinates, with the menu direction margins
and limits. Sample the header background inside the horizontal padding.
Keep the first and restored images identical in each rendering engine.

With the same working snapshot as the root menu edge test, explicit
normal wrapping restored all 72 long headings. All 720 layout checks,
144 long heading lines, 288 command text lines and 12 viewport checks
passed. Of 792 regions, 18 still exceeded the 1% limit. These were all
1× crops of the short Hebrew title ending in (2025).

Ruvue `568fc9a` with Ruvis `b1aef65` fixed the rounding of mixed-direction
text without explicit spans. With the same 12 reference images, the 18
short headings passed, all 720 boxes matched exactly and the maximum
channel difference over 792 regions was 1.

### Hebrew and Arabic menu captions

Use `node menu_direction.cjs --bidi` in `tools/reference`, then
`python -B tools/menu_direction.py "$CLI" git "$REFERENCE" --bidi` in the
workspace root. Add `--recheck "$CAPTURE"` to score saved images, or use
`menu_bidi` in `tools/visual_recheck.py` for a batch.

Compare Hebrew and Arabic menu items with Latin shortcuts, file names,
parentheses, digits and punctuation. Include three two-line headlines,
a disabled item, a link and mixed-direction subtitles. Repeat the provider
direction changes with inherited, explicit LTR and explicit RTL columns.
Keep the 226 CSS px width and the thresholds above. Check the exact text
in each slot, including spaces. A browser text range may have multiple
directional fragments on one line. Merge vertically overlapping fragments
before measuring the line, then score every line, chevron and row separately
with the 4 CSS px margin.

The local development snapshot based on Ruvue `e7122fb` and Ruvis
`4ddfe0a` matched all 1,620 box measurements. All 432 rows and 180
chevron crops passed. Of 936 line crops, 58 exceeded the 1% pixel limit.
These failures involved seven mixed-direction strings. All 108
wrapped headlines had two lines in the reference. This suite covers
static menu text, independently of single-line editor metrics.

### Wrapped menu button labels

Run `node menu_direction.cjs --button-labels` under `tools/reference` and
`python -B tools/menu_direction.py "$CLI" git "$REFERENCE" --button-labels`
from the root. Use `menu_button_labels` for offline review.

The [button example](../examples/menus/src/ButtonLabels.rv) puts seven
buttons in each 226 CSS px column. One column follows the provider and
two force opposite directions. Reverse the provider twice in both themes
at 1× and 2×. The long labels must wrap to two lines across the small,
medium and large sizes. The short Arabic label stays on one line.

Subtract both borders, horizontal padding and the fixed icon slots with
their margins to find the available text column. Check every Chrome line
center against that column within 1/64 CSS px. Compare the native text
box, icon slots, glyphs and control against the reference. Keep the
single-line label at its intrinsic width. Score each line and each icon
separately with the same four-pixel margin and limits as the whole row.

The first capture showed all 216 long captions on a single line. With
normal wrapping and a zero minimum width on the caption, all 1,224
layout boxes matched Chrome. Ruvue `0a27d2c` and Ruvis `474674f` passed
1,080 regions including 468 individual text lines. No channel differed
by more than six levels anywhere in the twelve frames.

### Expanded menu buttons

Run `node menu_direction.cjs --expanded-buttons` in `tools/reference` and
`python -B tools/menu_direction.py "$CLI" git "$REFERENCE" --expanded-buttons`
at the root. Use `menu_expanded_buttons` for offline review.

[ExpandedButtons.rv](../examples/menus/src/ExpandedButtons.rv) compares
13 rows in each of the same three direction columns. It covers all five
appearances, three sizes, both kinds of disabled button, a custom trailing
icon and a collapsed outline with the same caption as its expanded peer.
Check the expanded and disabled states and account for the 3px expanded
outline on both sides of the caption. Check the top border, its inner
edge and the fill at offsets 0, 2 and 3 CSS px from the top center.
Apply the existing line, icon and control limits independently.

On Ruvue `2cd9209` and Ruvis `2ca51f0`, the same native host ran before
and after the color change. All 2,592 boxes matched exactly. Preserving
the selected surface and trailing icon colors independently of the
disabled leading icon cleared 852 flagged regions. All 468 controls,
648 lines and 828 icons passed. The maximum channel difference was 6.
Native images returned byte-for-byte to the initial state. At 1× Chrome
changed the blue channel by one level on two light pixels and one dark
pixel after restoring direction. Both 2× references restored exactly.

[Availability.rv](../examples/menu-buttons/src/Availability.rv) pairs five
collapsed LTR and five expanded RTL menu button appearances with a native
disabled and an enabled control. In each theme and scale check all 37
states, including Tab, Enter, Space and pointer input on both icon slots.
Require the same focus, expanded and disabled state and click history.
Compare the viewport and apply the existing pixel limits with a 4px margin
to each button, label, icon and event log. Probe the four border midpoints,
interior fill and solid leading icon. Check each button and part edge
within 1 CSS px. Give the button an accessible name distinct from its
visible title so the font inspection targets the text leaf.
Use `node menu_availability.cjs` in `tools/reference` then
`python tools/menu_availability.py <cli> git <reference>` from the workspace.

With Ruvue `568fc9a` and Ruvis `b1aef65`, the expanded disabled outline
returned from 36px to 32px on keyboard focus, matching React. Hover and
press restored disabled colors on all five focusable expanded buttons.
Tab skipped the native disabled button. Only the enabled button fired,
once on Enter and once on pointer release. The initial comparison flagged
220 local pixel checks, 64 layout checks and 60 flat color checks.
Matching the viewport height on both sides removed a strip below the
example. Preserving the event counter as its own text run removed the
remaining 2× differences above 8 without changing any button pixels.
The final four cases passed 616 steps, 148 frame comparisons and 7,252
regions. All 7,104 button and part boxes matched exactly, the 48 font
checks passed and the peak channel difference was 6.

For enabled triggers use the same commands with `--activation` and
[Activation.rv](../examples/menu-buttons/src/Activation.rv). Check five
appearances in each direction across small, medium and large sizes and
three shapes. Alternate Enter and Space to expand each button, move onto
an icon, press, release and check that it closes. Check both held and
released pointer states, the final departure, focus and the exact event
sequence. Include the complete caption box and each individual text line
under the same 4px margin and pixel limits. Use the 1 CSS px edge limit
on controls, captions and both SVGs, including rows below the focused one.
Use `menu_activation` for offline review.

On Ruvue `568fc9a` and Ruvis `b1aef65`, the same host ran all four
configurations before and after the CSS changes. The outline now uses a
1px stroke during keyboard focus. This removes the 4px displacement of
the following rows. The hover styles keep the focus ring, and pressing
a transparent trigger gives the leading icon the caption color.
All 6,720 boxes matched exactly. The maximum channel difference across
2,520 lines was 1. The 620 steps include 168 frames and 9,408 regions.
All focus, font, name, expansion and event history checks passed.

The original strict comparison dropped from 592 failures to two and exited 1.
Both failures occurred at 1× in `hover8`, on the right edge of the circular
RTL subtle button at (439, 212). Chrome and native values were 245 and 243
in light mode, 56 and 58 in dark mode. The limit was one level.
The same probes matched at 2×. Separately, 101 pixels around rounded corners
exceeded eight levels, with a peak of 46. All regions met the 1% limit.

On Ruvue `225b3fb` with Ruvis `81cb7bc`, the rounded inset shadow fix
cleared both failures with the same example, CSS, references and limits.
All 20 probes in `hover8` matched Chrome, including 245 and 56 at (439, 212).
All 9,408 regions across 168 frames passed. The element trees stayed the
same. Only 48 pixels changed across 12 frames, and all 48 now match Chrome.
The 101 pixels above eight levels in 15 frames fell to 69 in nine frames.
No new pixels exceeded eight levels. The peak remained 46.

### Menu buttons in message actions

The [message actions example](../examples/menus/src/MessageActions.rv)
compares the default small size in `RMessageBarActions` with explicit
medium and large buttons. Each 226 CSS px container reserves 12 CSS px
on the provider's trailing side, including when a local direction
override reverses the order of the text and icons. Check the remaining
214 CSS px against Chrome. The seven captions occupy 2, 2, 2, 3, 1, 1
and 1 lines. Keep the same per-line, icon, row and viewport limits as for
standalone menu buttons.

Run `node menu_direction.cjs --message-actions` from `tools/reference`.
Use its output directory as the reference for
`python -B tools/menu_direction.py "$CLI" git "$REFERENCE" --message-actions`
from the workspace root. For archived results use `menu_message_actions`.

With Ruvue `2f861a4` and Ruvis `5efd91d`, inheriting the button size
resolved 180 height mismatches in 252 comparisons. The two explicit sizes
kept their original heights. All 1,476 layout boxes and 1,044 regions
passed across both themes, both scales and the LTR → RTL → LTR cycle.
The largest RGB channel difference was six.

The [split button example](../examples/split-buttons/src/MessageActions.rv)
places the existing 224 CSS px column inside the same action context.
Fluent SplitButton supplies its own medium default to both halves.
Check the explicit small and large rows too. The two halves must keep
their joined corners, label alignment, icon positions and menu names.
The example uses separate LTR and RTL providers and checks restoration
after switching back. It does not assert focus continuity.

Run `node split_direction.cjs --message-actions` from `tools/reference`.
Use this second directory for
`python -B tools/split_direction.py "$CLI" git "$REFERENCE" --message-actions`.
The offline suite is `split_message_actions`. Group both captures in
one manifest and verify the individual lines, arrows and button edges
using the original margins and limits.

When both halves inherited the small size, 360 of the 504 height checks
failed. Supplying the split button's own size resolved all 360. The
largest edge error across 1,152 layout boxes was below 0.006 CSS px.
All 1,368 regions passed. The report retains 1,338 pixels above eight
across the twelve split frames. Eighteen Hebrew line crops on the large
button had differences above eight within the 1% budget. The highest
fraction for any region was 9 of 1,408 pixels on the small menu half.

### Multiline menu subtitles

Run `node menu_direction.cjs --subtitles` under `tools/reference` and
`python -B tools/menu_direction.py "$CLI" git "$REFERENCE" --subtitles`
from the root. Use `menu_subtitles` for offline review.

The [subtitle example](../examples/menus/src/Subtitles.rv) uses seven
commands in each 226 CSS px column. Cover one to three subtitle lines,
an Arabic disabled action, a Hebrew title that wraps above its subtitle,
a two-line shortcut and two submenu indicators. Use ordinary menu items
because React 9.75.0 does not expose a subtitle on MenuItemLink.

Count visual lines after merging the fragments on each line. The title
contributes 20 CSS px per line and the subtitle contributes 14. Check
the leading edge of every line against the provider direction even when
the containing column uses a different direction. Center the shortcut or
arrow on the whole caption. Apply the menu limits to each row, text line
and arrow separately.

Ruvue `0a27d2c` and Ruvis `474674f` passed all 1,332 regions on one
host across four profiles. All 1,080 layout boxes matched exactly.
The 1,008 text crops, including 504 subtitle lines, differed by at most
one channel level. All 84 pixels above eight levels were inside submenu
arrows. Reversing the provider twice restored all four initial images.

### Two-line shortcuts beside bidirectional menu captions

Use `node menu_direction.cjs --bidi-shortcuts` in `tools/reference` and
`python -B tools/menu_direction.py "$CLI" git "$REFERENCE" --bidi-shortcuts`
at the workspace root. Recheck with `menu_bidi_shortcuts`. Keep the
226 CSS px column, provider reversal and both local overrides. Four
rows must wrap both title and chord. Two rows have single-line shortcuts.
The Hebrew subtitle stays on one line. Check both lines of the shortcut
that combines Latin keys and Arabic text. Apply the existing menu limits
to every row, every text line with the 4 CSS px margin and the viewport.
Require the original labels, slot alignment, disabled and link states,
five stable browser captures per state and exact restoration.

Ruvue 247fc9b and Ruvis 06a8e35 passed JEU7k1 against c5i36ctk in
40 steps across light and dark at 1× and 2×. All 720 boxes matched
exactly. The 216 rows and 792 visual lines differed by at most one
channel level. No viewport pixel exceeded eight and the original frames
were restored. The host still reported the skipped `line-height: 0` on
the shared switch track. These six commands contain no switch.

### Wrapped menu shortcuts

Capture with `node menu_direction.cjs --shortcuts` in `tools/reference` and
run `python -B tools/menu_direction.py "$CLI" git "$REFERENCE" --shortcuts`
from the workspace root. Use the `menu_shortcuts` suite in
`tools/visual_recheck.py` for offline batches.

At 226 CSS px the link, the publish command with a subtitle, and the disabled
command each wrap both their title and their shortcut. Check the second line
of each shortcut against the physical edge set by the Fluent provider.
Local direction sets the order of the slots. Check the five remaining commands
as single-line shortcut controls. Keep the same stability, restoration,
geometry, fill and pixel requirements as above. Apply the pixel limit to
each visual line as well as the entire item and viewport.

On the local Ruvue development snapshot based on `e7122fb` with Ruvis
`4ddfe0a`, allowing normal wrapping and applying the provider alignment
removed all 108 layout failures. The largest edge difference across 972
boxes was under 0.007 CSS px. The five controls matched their previous
pixels and nodes in all 180 instances. All 108 reflowed items improved by
whole-row pixel count. Of 900 text line regions, 76 still exceeded the
limit, including 12 newly affected by reflow. Twelve enclosing rows also
exceeded it. All 12 viewports passed. Retain these failures separately
from the mixed-language captions above.

### Selectable menu shortcuts and switch icons

In `tools/reference`, capture the React reference with
`node menu_direction.cjs --selectable`. From the workspace root run
`python -B tools/menu_direction.py "$CLI" git "$REFERENCE" --selectable`.
Use `menu_selectable` in `tools/visual_recheck.py` for offline batches.

The three columns exercise inherited direction, local LTR and local RTL as
the provider changes from LTR to RTL and back. Check the title, subtitle,
shortcut and indicator separately for checkboxes, radio items and switches.
The default switch thumb moves when checked. A custom `1em` SVG stays at
the provider's start edge in either state. Its 18 px box fits inside a
40 by 20 px track with a 1 px inset.

Check both lines of the Sync documents shortcut against its measured slot.
Keep the line box and the pixels at their original coordinates when scoring.
A 20 px box for two 20 px lines fails even when the second line is visible.

### Split actions with and without submenu triggers

From `tools/reference`, run `node menu_direction.cjs --split`. Run
`python -B tools/menu_direction.py "$CLI" git "$REFERENCE" --split`
from the workspace root. The offline suite is `menu_split_actions`.

`SplitActions.rv` covers eight pairs per column under inherited direction,
local LTR and local RTL. Use the same themes, scales, stability checks and
pixel thresholds as for menu direction. Check each group, each action,
each slot, each line of text, the divider and the submenu arrow. The
divider starts at the local flex start after physical padding. Compare
the group and action rectangles separately so a stretched trigger cannot
pass by sharing the right group bounds.

The submenu trigger skips empty mark and icon slots even when the list
reserves both. A trigger with just an accessible name and an arrow is
31 CSS px wide. A primary subtitle centers the submenu trigger at 32 px
high. A naturally wrapped title leaves the trigger stretched, as does
a pair of ordinary commands with a subtitle on the first command.
These checks cover resting items with `has-submenu`. The nested trigger
and popup interaction checks have separate fixtures.

### Links in split menus

Run `node menu_direction.cjs --split-links` under `tools/reference`, then
`python -B tools/menu_direction.py "$CLI" git "$REFERENCE" --split-links`
from the workspace root. Replay the capture with `menu_split_links`.

[SplitLinks.rv](../examples/menus/src/SplitLinks.rv) compares eight pairs
per column. Check inherited direction, local LTR and local RTL through
two provider reversals. Two links and two commands each have one compact
action with a leading divider. In a mixed pair the anchor and the command
are each the first of their type in React. Each occupies 130 of the 260
CSS px, including when a nested menu owns the second command. Keep
the row with a primary subtitle and the row with a wrapping Hebrew title
as controls for vertical alignment. Check both action bounds, the group,
each slot, every text line, the SVGs and the dividers at the existing menu
thresholds. Verify the actual href, accessible name and disabled state.

The first capture on Ruvue `2f861a4` and Ruvis `5efd91d` had 432 action
bounds outside tolerance, 180 missing or extra dividers and 630 regions
over the pixel limit. These counts overlap. The final capture on Ruvue
`2cd9209` and Ruvis `2ca51f0` used the same browser frames. All 2,052
boxes matched, including the 576 actions. All 1,656 regions passed. The
756 text regions had a maximum channel difference of 1. Across the 12
full frames, 168 pixels exceeded 8 within the existing limits.

### Subtitles on the second split action

Capture `node menu_direction.cjs --split-captions` in `tools/reference`.
From the root, run
`python -B tools/menu_direction.py "$CLI" git "$REFERENCE" --split-captions`.
Use `menu_split_captions` in the offline verifier.

[SplitCaptions.rv](../examples/menus/src/SplitCaptions.rv) varies which
action supplies the subtitle. Check the computed alignment and multiline
attribute in React before scoring either action. In a 52 px row, the
ordinary second command with a subtitle is 46 px tall and starts 3 px
below the row top. A submenu trigger with its own subtitle fills the same
height when the primary title wraps without a subtitle. Check the 66 px
rows as well. Keep the primary action stretched when it is shorter than
the secondary action. A link followed by a command has no second element
of the same type, so both actions stretch and no divider appears.

Compare the group, controls, slots, lines, dividers and icons under the
existing menu thresholds, including direction reversal and restoration.

On Ruvue `2cd9209` and Ruvis `2ca51f0`, the original four profiles had
108 layout failures and 432 failing regions. The same host and reference
frames passed after the split group used the last ordinary command's
subtitle state. All 2,304 box comparisons matched exactly. All 2,088
regions passed, including 1,152 text regions with a maximum channel
difference of 1. The 12 full frames retained 126 pixels over 8.

### Closed menu triggers in split actions

Run `node menu_direction.cjs --triggers` from `tools/reference`, then
`python -B tools/menu_direction.py "$CLI" git "$REFERENCE" --triggers`
from the workspace root. Use `menu_trigger_pairs` for offline replay.

`TriggerPairs.rv` compares direct `RMenuSubTrigger` buttons and the
trigger inside an `RMenu` anchor. The list reserves checkmark and icon
columns. A paired submenu trigger omits both empty slots. A standalone
trigger keeps them. The primary subtitle centers a 32 px trigger, while
a two-line primary title stretches the adjacent trigger to 52 px. The
popup stays closed. Check the accessible name separately from the
visible title, the disabled state, popup type and expansion, every slot,
the divider, each line of text and the arrow under the menu thresholds.

The first four profiles matched all layout edges. The first
line of `Invite collaborators to this workspace` exceeded the
pixel budget in all three columns when the provider switches to RTL.
See the grouped menu results below for the follow-up on those 12 failures.

### Submenu trigger labels and shortcuts

Run `node menu_direction.cjs --submenu-labels` under `tools/reference`,
then `python -B tools/menu_direction.py "$CLI" git "$REFERENCE" --submenu-labels`
at the workspace root. Replay the capture with `menu_submenu_labels`.

`SubmenuLabels.rv` compares eight closed triggers against React MenuTrigger
with MenuItem. Each profile switches LTR → RTL → LTR with inherited and
explicit directions side by side. Check the visible title independently
of the accessible name, including a named title overriding the default
slot, a two-line title, Arabic and Hebrew labels, disabled state, popup
state, icon, hidden checkmark space, subtitle, shortcut and custom arrow.
Score each row, text line and SVG with the existing 4 px margins and
menu thresholds.

With Ruvue `2f861a4` and Ruvis `5efd91d`, all 1,692 layout boxes matched
in 12 frames. The 648 text regions had a peak channel difference of 1.
The 252 viewport pixels above 8 were confined to built-in arrows, with
a peak difference of 15. All 1,368 regions passed. The existing skipped
`line-height: 0` declaration in `menu-item.css` remains in the host log.

### Menu checkmark slots and links without captions

Run `node menu_direction.cjs --marks` under `tools/reference`, then
`python -B tools/menu_direction.py "$CLI" git "$REFERENCE" --marks`
from the workspace root. The offline suite is `menu_marks`.

`Marks.rv` covers a 12 px and a 16 px custom `#checkmark`, the default
check, disabled and unchecked items, plain commands, links with and
without titles, and short secondary content next to a long title.
An explicit checkmark reserves 16 px even without a list-wide column.
Only a checked choice shows the glyph. Its inline alignment follows the
provider while the column follows the local row direction. Check the
hidden space via the next slot and score the full mark area separately.
A link with no caption keeps its accessible label and literal destination
without inserting a flexible gap between the icon and the shortcut.

The original menu direction limits apply to all four profiles. All 1,800
measured boxes matched in the first run. That run had 10 first-line failures for
`Workspace configuration and permissions` in the RTL provider frame.

### Menu item titles

Run `node menu_direction.cjs --content` in `tools/reference`, then
`python -B tools/menu_direction.py "$CLI" git "$REFERENCE" --content`
from the workspace root. The offline suite is `menu_content`.

[Content.rv](../examples/menus/src/Content.rv) compares 12 rows across
three columns. Reverse the provider twice while the other two columns
keep their own directions. An explicit title overrides default children.
A row with an icon and a shortcut but no title omits the subtitle.
Check the displayed text and accessible name, link destination, disabled
and checked states, slot edges, each text line, glyphs and switch track.
Keep the menu direction limits for all three frames in each profile.

The four profiles matched all 1,764 measured boxes and passed all 1,584
regional checks. Across the 12 frames, 42 pixels differed by more than
eight channel levels. All 42 fell inside the built-in submenu chevrons.
The 900 text regions differed by at most one channel level. Both
renderers restored their initial images.

### Changing menu language

Run `node menu_direction.cjs --localized` in `tools/reference`, then
`python -B tools/menu_direction.py "$CLI" git "$REFERENCE" --localized`
at the root. Use `menu_localized` for archived review.

[Localized.rv](../examples/menus/src/Localized.rv) switches eight commands
from English to Arabic, Hebrew and English again. Keep all 24 items mounted.
One column inherits the provider direction and the other two retain local
LTR and RTL. The Arabic to Hebrew transition must change every title without
changing direction. Check the text and boxes of the title, subtitle and
shortcut slots, the link, checkbox, disabled item and submenu arrows.
Apply the existing menu direction limits to every row, glyph and visual
line. Require matching geometry after restoring English and byte-identical
first and last native frames in all four configurations.

With Ruvue `568fc9a` and Ruvis `b1aef65`, all 1,392 measured boxes
matched. The export row grew from 46 to 66 CSS px between Arabic and
Hebrew. The checkbox title and its shortcut each took two lines in
English and Hebrew and one in Arabic. Both renderers restored the
English images exactly. All 1,356 regions in 16 frames passed. The
828 text lines differed by at most one channel level. The 120 pixels
above eight fell inside the submenu chevrons, with a peak of 15.

Use `--localized-focus` on both commands to check keyboard re-entry in
the same example. Tab back to Language with Shift+Tab, activate it with
Enter or Space, then use Tab to return to the remembered command.
Check Export in English and Arabic, the checkbox in Arabic and Hebrew,
and the two-line Hebrew export title in the inherited and local LTR
columns. Include forward and backward travel between all three lists.
Use the same region and geometry limits. Require the remembered focus
target, both pixels of the keyboard ring on all four sides, and identical
native frames on each return. The offline suite is `menu_localized_focus`.

The keyboard run reused the localization host. The checkbox grew from
32 to 52 CSS px when the language changed from Arabic to Hebrew. All
5,220 boxes and 480 focus ring samples matched exactly. The 3,156 text
lines differed by at most one channel level. All 5,136 regions passed.
The 492 pixels above eight fell inside the chevrons, with a peak of 15.
The native host restored all 16 return frames byte for byte. Chrome
changed one pixel by one level on the dark 1× return to Export. Both
visits had five stable browser frames and each used its own reference.

### Pointer states on RTL menu text

Run `node menu_direction.cjs --pointer` in `tools/reference`, then
`python -B tools/menu_direction.py "$CLI" git "$REFERENCE" --pointer`
from the workspace root. The `menu_pointer` suite reuses the `Content.rv`
entry. It can be scored together with `menu_content` in an offline batch.

In RTL, move the pointer between the title, subtitle and shortcut of
Export, press and release the shortcut, then move between the Arabic
link and its shortcut. Include a disabled link, a checkbox subtitle in a
local LTR column and a switch in a local RTL column. Use the center of
each browser text range before the move, rounded down to CSS pixels.
Verify the hovered and active rows. Check exact screenshot restoration
on release, leaving the items and reversing back to LTR. Apply the menu
direction limits to each frame, row, line, icon and switch track.

All four profiles passed with 8,232 matching boxes. Across 56 frames the
4,200 text lines differed by at most one channel level. The 240 pixels
above eight levels all fell inside default submenu chevrons. This check
covers pointer styling in the menu list. Nested popup placement is
measured separately.

### Keyboard focus on RTL menu text

Run `node menu_direction.cjs --keyboard` in `tools/reference`, then
`python -B tools/menu_direction.py "$CLI" git "$REFERENCE" --keyboard`
from the workspace root. The offline suite is `menu_keyboard`.

Use Tab and Enter on Reverse in [Content.rv](../examples/menus/src/Content.rv).
Tab into the first list and visit nine more items with ArrowDown, including
the disabled link. Test End and Home. Tab to the second list, move down one
row, enter the third list and use Shift+Tab twice. Verify the remembered
row in each column, the 2px focus ring on all four edges, the text lines
and the usual menu layout and pixel limits. Require exact frame restoration
on Home and on both backward entries.

Across 68 frames, all 9,996 boxes matched. The 5,100 text regions differed
by at most one channel level. All 544 focus ring samples passed. All 306
pixels above eight channel levels were inside the submenu chevrons.

### Direction of open menus

Run `node menu_popup_direction.cjs` under `tools/reference`, then
`python -B tools/menu_popup_direction.py "$CLI" git "$REFERENCE"`
from the workspace root. The offline suite is `menu_popup_direction`.

`PopupDirection.rv` crosses the provider direction with a local direction
on the trigger. Each of the 16 cases starts with a fresh document.
Tab to Next and advance the direction pair with Enter. Tab to Actions,
open the menu, enter Share with the provider's forward arrow, and
return with the opposite arrow. Check focus on Share, Mail, then Share
again. Require byte-identical first and last captures within each case.

Score the trigger, both panels, commands, captions, F2 and the arrow in
the original viewport. Apply the menu limits to each region, including
one 4 CSS px margin. Moving the image to compare the interior of two
panels is a separate diagnostic and cannot change any pass decision.

The initial run matched all 272 caption, shortcut and chevron boxes
relative to their own popups. All 16 cases restored focus and pixels.
Absolute coordinates initially failed for 276 of 560 regions. The main
popup followed the trigger direction when it differed from the provider,
and the submenu always opened to the right. The original report also
recorded 389 regional and 18 viewport pixel failures.

`RMenu` now selects the opening edge from the Fluent provider. LTR uses
`below-left` and `right-start`. RTL uses `below-right` and `left-start`.
With room on both sides, the root and child panels start at x = 402 and
535 in LTR, or 360 and 227 in RTL, regardless of the trigger's local
direction. All 560 regions matched their original browser coordinates.
The 16 cases restored focus and pixels. The fixture leaves space for
both panels and does not test flipping near a viewport edge.

### Grouped menu direction results

The follow-up used the Ruvue working snapshot based on `2627175` with
the data attribute and E12 event changes, and Ruvis `fb8d163`. The
consumer copy used the single-event API at the three custom event call
sites. Each example used a separate native host for its profiles. The
five groups reused the original browser captures and limits.

| Suite | Previously failing checks selected for review | Still failing in that set | Other regional pixel failures |
| --- | ---: | ---: | ---: |
| Mixed-direction text | 58 | 0 | 0 |
| Selectable shortcut height | 36 | 0 | 190 |
| Split trigger first line | 12 | 0 | 0 |
| Checkmark row first line | 10 | 0 | 0 |
| Open menu placement | 276 | 0 | 208 |

All 36 `Ctrl+K Ctrl+S` slots now measure 40 CSS px on two lines.
The 190 remaining regions comprise 82 text lines, 45 switch tracks and
63 thumbs. The renderer skipped `line-height: 0` on the switch track.
The open menu retains 104 caption and shortcut crops and 104 enclosing
item or panel crops above the pixel limit. These areas overlap. No
additional region crossed the limit. The distinct wrapped shortcut suite
was outside this review.

The five suites cover 32 cases, 408 steps and 96 frames. All viewports
passed. The strict regional check flagged 398 of 6,680 areas in this
capture. The targeted reviews below record the fixes. Use the five suite names above with repeated
`--recheck` arguments to `tools/visual_recheck.py`. Pass the resulting
`archive.json` to `python -B tools/visual_archive.py ARCHIVE --pixels`
to distinguish captures from different examples sharing a file name.

### Nested triggers with icons and a wrapped caption

Run `node menu_popup_direction.cjs --trigger-details` in `tools/reference`,
then `python -B tools/menu_popup_direction.py --trigger-details "$CLI" git "$REFERENCE"`
at the workspace root. Use `menu_popup_trigger_details` to recheck the capture.

[PopupTriggerDetails.rv](../examples/menus/src/PopupTriggerDetails.rv)
opens the parent, enters the child and returns with the opposite arrow key.
Compare the local button icons with the provider-directed menu. The hidden
checkmark reserves a column. The item icon aligns with the first line of
the Arabic title. F2 and the arrow center on the title and Hebrew subtitle
together. Check the text runs, expansion, focus, restoration and both
popup bounds under the existing menu thresholds.

On Ruvue `2f861a4` with Ruvis `5efd91d`, 16 cases completed 248 steps.
Changing the open subtitle to the Fluent hover foreground affected only
the 16 child-open frames. The original 664 region failures fell to 632
of 1,120. All 800 layout checks were within 0.5 CSS px. Focus and return
frames matched. Two issues were sent
to Ruvue and Ruvis as `menu1315`. The counts include overlapping regions.

* At 1×, the browser drew colored edges on Rename and Delete while the
  native host used grayscale. The 48 lines, their captions and their rows
  account for 144 failures.
* At 2×, the same button started at 392.359375 CSS px and was 115.265625 px
  wide on both sides. The native root panel started at 392 in LTR and 208
  in RTL. Chrome placed it at 392.5 and 207.5 respectively. The child
  inherited the offset. All 160 lines matched within 8 when compared
  relative to their respective boxes for diagnosis. The original absolute
  coordinates still yield 488 failures across the panels and their contents.

**Resolved in the targeted replay.** On Ruvue `2cd9209` with Ruvis
`2ca51f0`, both levels of `RMenu` use `pixel-snap` with the original zero
gap. Using the same 48 reference frames and absolute coordinates, all
800 layout boxes matched exactly, including 64 popup boxes. The maximum
channel difference across 320 text regions was 1. All 632 previous region
failures cleared with no new failures across 1,120 regions. The full
frames retained 62 pixels over 8, within the established limits.

### Wrapped labels in open menus

Run `node menu_popup_direction.cjs --wrapped` in `tools/reference`.
From the workspace root run
`python -B tools/menu_popup_direction.py --wrapped "$CLI" git "$REFERENCE"`.
Use `menu_popup_wrapped` for offline review alongside `menu_popup_direction`.
Both suites cover two themes, two pixel densities and four combinations
of provider and trigger direction. Open Share, enter the child menu and
return. Require the original focus and identical first and last frames.

[PopupWrapped.rv](../examples/menus/src/PopupWrapped.rv) puts a long Arabic
command, a Hebrew subtitle with a Latin file type and F2 in the same row.
The reference menu is 300 CSS px wide. The command occupies two lines
above a 14 px subtitle. F2 centers on the 54 px caption block. Merge
overlapping bidirectional fragments on each line and check the leading
edge against the provider direction. Score each line at its browser
coordinates with the same 4 CSS px margin as the other menu regions.

The targeted run used Ruvue `0a27d2c` and Ruvis `474674f`. Each entry
shared a native host across its profiles. Offline review reproduced
the following results from 120 frame pairs and 576 steps.

| Suite | Cases | Regions | Regions above the pixel limit |
| --- | ---: | ---: | ---: |
| `menu_selectable` | 4 | 1,728 | 0 |
| `menu_shortcuts` | 4 | 1,188 | 0 |
| `menu_popup_direction` | 16 | 560 | 208 |
| `menu_popup_wrapped` | 16 | 928 | 336 |

All 190 previously flagged selectable regions and 88 shortcut regions
passed. The renderer still reported skipping `line-height: 0` on the
switch track. Both popup suites matched browser coordinates exactly
across 560 and 608 boxes respectively. The wrapped suite also checked
320 line crops. Focus, restoration, viewport and flat-color checks passed.

The original popup retained all 208 regional failures. Its 48 native
frames were byte-identical to the earlier capture. The wrapped case
introduced 336 regional failures on its first run. These counts include
overlapping parent regions. In the original suite 104 label crops
exceeded the limit. In the wrapped suite 152 line crops exceeded it.
In each set the flagged crops exactly matched the crops with colored
text edges in Chrome and grayscale edges in the native image, using a
channel spread greater than three as a diagnostic. The submenu trigger
has a positioned wrapper with no paint of its own.

The targeted follow-up used Ruvue `2f861a4` and Ruvis `5efd91d`.
Keep the earlier results above for comparison. Both real menu hosts
passed the original limits against the same Chrome images and boxes.

| Popup | Cases | Frames | Layout boxes | Text crops | Failed regions before → after |
| --- | ---: | ---: | ---: | ---: | ---: |
| Direction | 16 | 48 | 560 | 224 | 208 → 0 |
| Wrapped | 16 | 48 | 608 | 320 | 336 → 0 |

The grouped offline review covered 496 steps and 1,488 regions. All
1,168 layout boxes matched exactly. Text differed by at most one
channel level. Each suite had 62 pixels above eight levels, all inside
the Share chevron and within the original 1% budget. The two results
cover settled popups, including focus and return to the trigger.
The animation samples below have separate results.

### Multilingual text inside a submenu

Run `node menu_popup_direction.cjs --child-wrap` in `tools/reference`
and `python -B tools/menu_popup_direction.py --child-wrap "$CLI" git "$REFERENCE"`
from the root. Use `menu_popup_child_wrap` for offline review.

[PopupChild.rv](../examples/menus/src/PopupChild.rv) keeps the main menu
short and places a long Arabic command with a Hebrew subtitle and F4 in
its child. Cross the four provider and trigger direction pairs with
both themes and both pixel densities. Open Share, move from Mail to the
wrapped command, move back and close the child. Require the same parent
position throughout and the same child position during keyboard travel.
Check the focus target and both pixels of the outline on all four sides.
Compare each line, shortcut, panel and item in viewport coordinates with
the 4 CSS px margin and the usual menu limits. Require exact restoration
when returning to Mail and again when returning to Share.

With Ruvue `225b3fb` and Ruvis `81cb7bc`, the 16 cases ran 376 steps
and captured 80 frames using one menu host. All 1,056 boxes and 640
focus outline samples matched. The 138 CSS px parent stayed in place.
The child was 300 CSS px wide. The second command occupied two title
lines above a 14 CSS px subtitle, with F4 centered on the caption.
Both keyboard returns restored the original pixels in every case.

In the first capture, all 240 parent text regions differed by
at most one level. In the 48 frames with a visible child, each of its
five lines had colored edges in Chrome and grayscale edges in Ruvis.
All 240 child text regions exceeded the 1% limit. Including overlapping
labels, items and panels, 552 of 1,536 regions failed. Ruvue received
the case for Ruvis to investigate under `menu1327`. Preserve the original
limits when rechecking after the renderer fix.

The first capture listed the eight outline probes per frame with the
interior samples. Offline verification separated them into `marginProbes`
and confirmed the same coordinates and scores for every region.

With Ruvue `721ff4a` and Ruvis `e35345f`, the same 16 cases and 80
reference frames reduced the failing regions from 552 to 368, with
no new failures. All 1,056 boxes and 640 focus probes matched. The
32 frames with the child closed were unchanged. When the long command
had focus, all 80 child text regions matched the browser's colored edge
counts. Opening the child and returning to Mail still left 160 failing
text regions and 208 overlapping item, panel and label regions. Keep
these 32 frames open. The equal-height short menu retains its previous
component capture and a separate renderer check of 32 grayscale labels.

In the light theme, Chrome used `z-index: auto` on the focused item and
`z-index: 1` on its `::after` outline. Raising the whole row in Chrome
reproduced the native grayscale result in all 40 Mail-focused text
regions across LTR and RTL at both scales. Restoring the styles restored
the original images. The browser experiment does not change the reference.
Ruvue and Ruvis received the drawing order evidence under `menu1328`.
The joint replay used Ruvue `247fc9b` and Ruvis `06a8e35`. The focused
menu item now keeps its normal paint order and only its absolute,
pointer-transparent outline uses `z-index: 1`. Both the ordinary and
standalone selectors target that outline. That run kept the independent rules for menu groups and split actions.
The grouped child check below covers the subsequent change to menu groups.

All 368 previously failing regions passed. Only the child panel in
the 32 Mail-focused frames changed. All 480 text lines matched Chrome's
colored edge counts with a peak channel difference of one. All 1,056
boxes and 640 focus probes matched. The same 106 pixels above eight
remained inside the arrow, with a peak of 31. All 1,536 regions passed.
The short equal-height submenu kept its earlier component evidence and
the separate renderer check of 32 grayscale lines.

For an offline diagnostic, run
`python -B tools/menu_text_edges.py "$REFERENCE" "$NATIVE_CAPTURE"`.
It compares each line within its measured bounds, counting pixels where
the highest and lowest RGB channels differ by more than three. It reports
240 parent lines and splits the child lines by focus between Mail (160)
and the wrapped command (80). The visual check still includes the
4 CSS px margin and uses the same per-region threshold.

### Contiguous commands in a submenu

Run `node menu_popup_direction.cjs --child-group` in `tools/reference`
and `python -B tools/menu_popup_direction.py --child-group CLI git REFERENCE`
from the root. Use `menu_popup_child_group` for offline checks. Put Mail
and the wrapped command in one MenuGroup. Require adjacent rows with
no list gap and a group box spanning their union. Compare the group,
both rows, individual text lines, shortcut and the entire two-pixel
focus outline as focus moves down and back. Keep the same 16 direction,
theme and scale combinations, five-frame stability, restore checks and
thresholds as the ungrouped child.

[PopupGroup.rv](../examples/menus/src/PopupGroup.rv) keeps both rows
inside the same group. Without a header, the rows are 32 and 66 CSS px
high and the group is 98 CSS px high. The popup is 300 × 108 CSS px.

On Ruvue `3dd1109` and Ruvis `d5f54fe`, the first run (`menu1358`)
found 400 overlapping pixel failures in the 32 Mail-focused frames.
The native group raised the entire focused row. Chrome kept the row at
`z-index: auto` and raised only the outline. Temporarily raising the
row in Chrome reproduced the original native pixels on all 20 sampled
child lines with Mail focused. Removing that style restored each reference.

The `menu1359` run removed the group override and kept the shared
pointer-transparent focus ring. Only the 32 Mail-focused frames changed
and all changed pixels stayed inside the group. All 1,104 boxes matched
exactly, all 480 lines matched colored edge counts with peak difference
one, and all 640 outline probes passed. On the two-pixel horizontal
strip between the rows, excluding four CSS px at each rounded end,
all 67,680 pixels matched exactly. All 1,584 regions passed. The 106
pixels above eight stayed within the Share arrow. Split actions retain
their own rule and are outside this comparison.

### Two-line headings inside a multilingual submenu

Run `node menu_popup_direction.cjs --child-heading` in `tools/reference`.
Use the resulting directory as `$REFERENCE` in the following commands.
The first command prints the native capture directory. Use that directory
as `$NATIVE_CAPTURE` for the second command.

```sh
python -B tools/menu_popup_direction.py --child-heading "$CLI" git "$REFERENCE"
python -B tools/menu_text_edges.py "$REFERENCE" "$NATIVE_CAPTURE"
python -B tools/menu_child_flow.py "$REFERENCE" "$NATIVE_CAPTURE"
```

The [PopupHeading example](../examples/menus/src/PopupHeading.rv) adds
a group heading to the contiguous commands. Check that the group takes
its accessible name from the heading and that the provider direction
controls both lines even when the trigger has the opposite direction.
The year in parentheses wraps onto its own line. Measure the 290 × 32
header and the centered 274 × 40 text box separately. The text overhangs
by four CSS pixels at each vertical edge. The first command starts at the
bottom of the header. The group is 130 CSS px tall inside a 300 × 140 panel.

Use the same 16 combinations, focus sequence, five stable browser captures,
four-pixel line margins and acceptance limits as the untitled group.
Inspect both sides of the header padding for flat color. Keep the focus
ring checks on the active command and compare both return pairs exactly.
Use `menu_popup_child_heading` for grouped offline scoring.

On Ruvue `92faa30` and Ruvis `1cfa0da`, one Rust host passed 16 cases
(376 steps, 80 frames). All 1,200 boxes matched Chrome. All 576 padded
text regions had a maximum channel difference of 1 and matching color
fringe counts. This includes 96 heading lines. The last command above
compares seven lines relative to the child panel in each open frame.
Changing only the trigger direction left all 168 pairs of crops
pixel-identical in each renderer, including 48 heading pairs.

All 640 focus outline samples passed. The 67,680 pixels between commands
matched exactly, as did the 32 return pairs within each renderer.
Across full frames, all 106 pixels differing by more than 8 were inside
the Share chevron (peak 31). Keep these in the full-frame results.
The 900 px viewport leaves enough room for the submenu and does not
exercise narrow-window placement fallback.

### Resizing an open multilingual submenu

Run `node menu_popup_direction.cjs --child-resize` in `tools/reference`.
Run `python -B tools/menu_popup_direction.py --child-resize CLI git REFERENCE`
from the root. Use `menu_popup_child_resize` for grouped offline scoring.
The same [PopupChild example](../examples/menus/src/PopupChild.rv) keeps the
keyboard focus inside a long child menu while the window changes width.
Cross both provider and local directions with both themes and both pixel
ratios. Use reduced motion and settle for 500 ms per action.

At 900 CSS px the child opens on the provider's preferred side. At 720 it
must flip horizontally. Move from Mail to the wrapped command and narrow
the window to 590. Neither horizontal side fits, so Chrome centers the
child above Share, with the panel top at −1 CSS px. Keep this coordinate
when scoring layout. Clip the comparison margin to the visible viewport.
Restore 720 and 900, move back to Mail and close the child with the
provider's direction key. Require identical screenshots for each of the
three repeated states. Apply the same line, shortcut, panel, focus ring
and pixel checks as the fixed-width child. Report failures by width.

The `menu1357` run used Ruvue `3dd1109` and Ruvis `d5f54fe` in one menu
host for 16 cases and 632 steps. All 144 frames retained the expected
focus. All 48 pairs of repeated native frames were byte-identical.
Offline replay checked 3,072 regions against the original Chrome images.

| Width (CSS px) | Frames | Failed boxes | Failed regions | Failed text lines |
| --- | ---: | ---: | ---: | ---: |
| 900 | 80 | 0 / 1,056 | 0 / 1,536 | 0 / 480 |
| 720 | 48 | 0 / 768 | 0 / 1,152 | 0 / 384 |
| 590 | 16 | 112 / 256 | 384 / 384 | 128 / 128 |

At 900 and 720, every box matched exactly and the text peak was one.
At 590, Fluent tried seven positions for a 300 × 110 panel. The preferred
side overflowed by 90 CSS px and the opposite side by 48. The top
placement overflowed by one and won the best-fit comparison. Chrome put
the panel at (166, −1) in LTR and (124, −1) in RTL. The native host
clamped it to (0, 109) or (290, 109), covering part of the parent menu.
All seven child boxes in each frame moved by the same amount. Measured
relative to each panel, all 80 child lines including the four-pixel
margin matched colored edge counts and had a peak difference of one.

Run `python -B tools/menu_child_flow.py "$REFERENCE" "$NATIVE_CAPTURE"`
on the saved resize capture to compare five lines relative to the child panel
with the same four-pixel margin. Pair frames 1 and 2 with Mail focused,
then frames 3 and 4 and frames 5 and 6 with the long command focused.
Across the 16 cases, each renderer reproduced all 240 line crops exactly
when the window changed width. Separately, hold the provider direction
fixed and reverse only the trigger direction (modes 0 and 3, 1 and 2).
All 280 crop pairs across the seven open frames were identical within
each renderer. Both checks use the original captures. They measure text
relative to its panel and cannot establish the panel's viewport position.

Keep the original viewport scores. The 560 findings at 590 include 112
layout, 384 regional pixel, 48 flat color and 16 full-frame failures.
These checks overlap. Ruvue passes the ordered candidates to Ruvis,
which selects a position before shifting the panel along its cross axis.
The local `target/rust/integration932/menu1357` directory holds the
capture manifest, `receipt.json`, `offline.json`, the browser placement
trace in `floating.json` and the diagnostic crops' scores in `relative.json`.

The `menu1365` host linked Ruvue `84ae040` and Ruvis `6d3fba0`.
All 16 resize cases passed across 144 frames. All 2,080 layout boxes
matched, all 992 text lines had peak error at most one, and all 1,152
focus samples met the limit. At 590 px the original 560 findings cleared.
The count of pixels over eight fell from 704,388 to 22, including
eight new locations in `added.json`. All 128 frames at 720 and 900 px
were unchanged. Keep the resize result separate from direct opening.

#### Choosing among submenu positions

From the workspace root, run
`node tools/reference/menu_fallback.cjs "$REFERENCE"` with the saved
`--child-resize` browser directory. This runs Fluent's flip and shift
middleware on fixed rectangles. The output lists the signed overflow
on three sides at each attempt, the chosen position and the coordinates
before and after shifting. It checks 24 saved light-theme frames and
adds 72 synthetic viewport cases and 36 clipping controls. Only the
original 24 have browser images. The 132 results and all 834 attempts
matched the instrumented browser bundle in `menu1363`.

In LTR with a 360 px viewport height and the same centered trigger,
the 300 × 110 panel moves from above to the left between widths 683 and
684. At 684 both positions overflow by one pixel. The earlier left-start
candidate wins and keeps x = −1. The default shift moves along the side
of the anchor, so it leaves that horizontal overflow alone. At 685 the
unrounded x is −0.5 and at 686 it is zero. In RTL the side order reverses.

When a side fits but every alignment overflows vertically, check the
first signed cross-axis value before applying shift. For the LTR
900 × 100 case with anchor (407, 67, 128, 32), the centered right
position wins with (−65, −28, 38) over right-end (−65, 11, −1).
Shift then changes y from 28 to 0. The `cover` and `free` controls
allow movement across the side as well. Only `cover` limits that movement
to maintain contact. These controls are separate from the menu defaults
and do not replace the 590 px viewport results.

### Submenu entrance direction

Run `node menu_popup_motion.cjs` in `tools/reference` and then
`python -B tools/menu_popup_motion.py "$CLI" git "$REFERENCE"` from the
workspace root. Use `menu_popup_motion` with `tools/visual_recheck.py` for
offline verification. The sample shares the provider and local direction
pairs in `PopupDirection.rv`. After the root panel settles, enter Share,
return to its trigger, then enter it again. Check focus on every sample.

Pause both Fluent effects and require five stable captures per time point.
Use 0, 50, 100, 200, 300 and 400 ms for normal motion and 0 and 1 ms for
reduced motion. The submenu moves 10 CSS px toward its opening side. Compare
the four enclosing device pixel edges exactly on the painted panel and on
the Mail and Link slots. Apply the same 4 CSS px margin, 1% pixel budget
above 8 and flat colour tolerance of 1. Require identical first and second
entrance images at each time point within each renderer.

With the provider set to RTL, the initial panel started 20 CSS px too far
left. Mirroring its horizontal translation fixed the panel and both labels
without changing the settled position. The same working snapshot used in
the grouped review passed all 32 motion cases, 256 frames and 768 regions.
The 900 CSS px viewport leaves room for either direction.

### Submenu collision and label motion

Use `node menu_popup_motion.cjs --narrow` in `tools/reference`, followed by
`python -B tools/menu_popup_motion.py "$CLI" git "$REFERENCE" --narrow` in
the workspace root. Use `menu_popup_flip` and `menu_popup_motion` together
in a single offline review. Keep the timing, pixel thresholds, focus checks
and exact label edges above. At 400 CSS px, check the anchor bounds before
opening. The preferred side must be too small, the opposite side must fit
and the settled panel must touch the trigger on that side.

For a flipped panel, the slide used to start 20 CSS px away from the
browser's initial position. On open, RMenu reads the selected physical
side from the stationary dialog after layout. A top placement slides up.
If the selection is unavailable, the horizontal fallback checks whether
the dialog lies entirely beyond the opposite edge of its anchor.
The open and return keys always follow the provider.

The narrow and wide groups passed 64 cases, 512 frames and 1,536 regions
on the same menu host. The 256 wide images matched the previous native
images byte for byte. Narrow changes were confined to the 128 intermediate
images. The first frame is transparent, so its geometry needs a separate
check. These results cover opening and reopening. Parent text rasterization
and resizing a panel during its entrance remain outside this measurement.

### Opening a multilingual submenu above its trigger

Use `node menu_popup_motion.cjs --above` in `tools/reference`. With
`PopupChild.rv`, start at 590 × 360 CSS pixels before opening either
panel. Use the four provider and trigger direction pairs, both themes,
both pixel ratios and both motion modes. Press the provider's opening
key, return to Share with its closing key and open again. Mail must
receive focus each time. The initial position of the transparent panel
is measured separately from its pixels.

Fluent React 9.75.0 chose the top placement for every case on Chrome
159. The 300 × 110 panel stayed at x = 166 in LTR or 124 in RTL. Its
bottom edge ended at the trigger's top, y = 109. Preserve the final
y = −1 even though the uppermost pixel is outside the window.

| Time (ms) | 0 | 50 | 100 | 200 | 300 | 400 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Top (CSS px) | 9 | 4 | 2.094492 | 0.101184 | −0.764454 | −1 |

Reduced motion used the same endpoints at 0 and 1 ms. The browser
reference in `menu1364` contains 32 cases and 256 frames. Each accepted
image has five identical captures. Nine unstable attempts triggered
retries of the affected cases. The discarded images differed from the
accepted versions by at most eight levels. All 128 open and reopen
pairs matched exactly.

From the workspace root, compare the two browser recordings with
`python -B tools/menu_above_reference.py "$ABOVE" "$RESIZE"`, using the
`--above` and `--child-resize` reference directories. Settled panel and
slot boxes and all five lines matched after both paths to the same width.
Reversing only the trigger direction preserved all line geometry. Of
640 paired crops, 96 differed on the second Arabic line while the Actions
button showed through the fading panel. All changed pixels lay inside
the button's initial text and icon bounds. The signed difference between
the two images followed the initial difference times the remaining
transparency to within 1.033 levels. Include those pixels in scoring.

For the native comparison use
`python -B tools/menu_popup_motion.py "$CLI" git "$ABOVE" --above`
and the offline suite `menu_popup_above`. Require exact enclosing device
pixel edges for the panel and the Mail, caption, subtitle and F4 slots.
Score those five rectangles and the five individual text lines with the
same 4 CSS px margin, clipped to the viewport, 1% budget above eight
and flat tolerance of one. Require identical reopen images within each
renderer. The browser recording alone does not establish native parity.

When both groups are due, add `--bundle` to the reference comparison.
It prints a fresh directory under `target/rust` containing both sets of
images and measurements. Run `python -B tools/menu_popup_motion.py "$CLI"
git "$BUNDLE" --above-resize` once in place of the two individual runs.
The 16 resize cases and 32 entrance cases share one matrix, one example
entry and one capture record. The offline plan in `menu1364/joint.json`
verified all 1,992 actions and 400 screenshot paths before native
capture. Use `menu_popup_above_resize` for offline scoring of the
combined run.

Run `python -B tools/menu_child_endpoints.py "$BUNDLE"` to compare
the five settled lines after narrowing the viewport with the same lines
after opening directly at 590 px. Append the combined native capture
directory to make the same comparison within the native renderer. The
fixtures deliberately focus different rows. The long command keeps focus
after resizing, while Mail receives focus on open and reopen. Compare
the original viewport coordinates with a 4 CSS px margin, including the
two lines of the Arabic title separately. In Chrome all 320 pairs were
pixel-identical across these paths. This diagnostic does not change
the thresholds for comparing each frame against Chrome.

The combined `menu1365` capture used one host for 48 cases, 1,992
steps, 400 frames and 5,632 regions. The native renderer reproduced
all 320 settled line pairs exactly. The initial direct opening failed
the strict comparison. All 1,280 untransformed layout boxes matched
Chrome. The 64 final F4 slots have identical pixels but one painted
edge differs by one physical pixel. Static drawing rounds CSS edges
before scaling, while the reference encloses the fractional box.
Keep all 64 observations in `f4.json`.

At 50, 100, 200 and 300 ms, 640 lines had different color fringing.
The 128 partially transparent frames failed 1,280 overlapping region
checks. Retain the original 1,344 findings, including F4. The first
score, offline replay and pixel archive agree on the affected regions.
After a renderer fix use only the 32 direct-open cases with `--above`.
Keep the original references listed in
`target/rust/integration932/menu1365/next.json` and the same limits.

The `menu1367` recheck used Ruvue `30311a2` with Ruvis `500d57a`.
The 32 direct-open cases shared one menu host and covered 1,360 steps,
256 frames and 2,560 regions. Only the 32 images at 50 ms changed.
All 320 region failures at that time cleared. Across the 160 text lines
the largest channel error was 2, with small differences in color-edge
counts on 12 lines. There were no new pixels above 8 or new failed checks.
All 1,280 untransformed boxes matched, and the 64 F4 observations were
unchanged. The 100, 200 and 300 ms samples still failed all 960 region
checks across 96 frames. Adjacent rows can overlap in outward-rounded
paint bounds during a fractional translation even when their layout
boxes only touch. Keep those 960 findings separate from F4. The next
renderer check uses `menu1367/next.json` with the same direct-open actions,
including the passing 50 ms frames and both endpoints as controls.

With Ruvue `1d7c771` and Ruvis `b7cc54b`, the `menu1369` capture cleared
the remaining 960 region failures. Only the 96 affected images changed.
The 160 controls remained byte-identical. All 1,280 layout boxes matched
and all 2,560 regions passed their pixel budgets. The peak channel delta
across 640 moving text lines was 2. On 96 lines, a small channel change
altered the count of pixels classified as colored. Flat samples matched
exactly. Across the full images, the number of pixels over 8 dropped from
299,968 to 396, with no new locations. The strict archive still reports
the same 64 F4 edge differences. The corresponding layouts and F4 pixels
match. Preserve both the raw archive and the comparison in
`target/rust/integration932/menu1369/status.json`.

Run `node menu_child_transition.cjs` in `tools/reference` for the separate
mid-entry resize check. Pause both Fluent animations and measure the
same child panel before and after each resize for five consecutive frames.
Chrome 159 and Fluent 9.75 changed sides in all 64 in-flight resizes at
50, 100, 200 and 300 ms, keeping the same animation objects, time, focus
and opacity. The two slide direction variables followed the new side.
At 400 ms the 16 final resizes changed those variables with zero remaining
translation. Across both scales and all four direction combinations,
the largest change in a label's panel-relative geometry was below 0.0001
CSS px. The browser evidence in `menu1366/receipt.json` covers geometry
only. The combined native matrix covers resizes after settling and
direct opening above the trigger. The next comparison checks changes
of placement during the animation.

### Resizing during submenu entry

For the pixel comparison, run `node menu_child_transition.cjs --frames`
in `tools/reference` and
`python -B tools/menu_child_transition.py "$CLI" git "$REFERENCE"`
from the root. Append `--recheck "$CAPTURE"` to rescore saved native frames.
Use both themes, 1× and 2×, all four provider and trigger direction pairs,
and two width sequences. Start at 900 or 590 CSS px, resize to 720,
then to the other endpoint, back to 720, back to the starting width
and finally to the other endpoint. Keep the viewport height at 360.
Record the initial frame and both sides of each resize at the same
animation time. Check focus on Mail and its return to Share on close.

The 32 scenarios have 1,744 actions and 352 frames. Chrome produced five
identical images per accepted frame. Ten of 427 attempts were unstable
and remain in the capture log. Compare the panel and four content boxes
against the untransformed layout within 0.0001 CSS px, then require exact
enclosing physical edges for the painted boxes. Score those five regions
and each of five text lines with a 4 CSS px margin. Allow at most 1% of
each region above 8 levels of channel error and a maximum error of 1 at
the flat panel sample. Keep the settled F4 edge checks in the raw report.

Use `python -B tools/menu_child_endpoints.py "$ABOVE" --transition "$REFERENCE"`
to cross-check both browser captures at a width of 590 CSS px. Compare
the five lines with 4 CSS px margins at the same elapsed time and screen
coordinates. All 560 pairs matched pixel for pixel, including the Arabic
title, Hebrew subtitle and F4 shortcut.

The separate `menu1368` run used one Rust host with Ruvue `1d7c771` and
Ruvis `b7cc54b`. On viewport changes, the open submenu reads the selected
placement from its dialog and updates the slide offsets in the same
animation. All 1,760 layout boxes and all 3,520 pixel regions passed.
The 128 in-flight changes preserved the visible slide and fade at the
sampled times. Flat samples matched exactly. The largest channel error
inside a moving line was 2. Across the full images, 536 pixels exceeded 8.
These headless captures cannot rule out an intervening desktop presentation
before a viewport callback runs.

Keep the 312 differences in the strict paint report. Use
`python -B tools/menu_child_bounds.py "$REFERENCE" "$CAPTURE"` for a
separate explanation. During a transform, the renderer encloses the
untranslated box on the physical pixel grid and encloses it again after
the translation. This accounts for 248 comparisons against a single
enclosure of the Chrome rectangle. After settling, logical edge snapping
accounts for 64 F4 comparisons. Each difference affects one horizontal
edge by one physical pixel. The largest channel error in those regions
was 1. The diagnostic reproduced all 1,760 reported drawing bounds.
It leaves the original scores unchanged. The source and result hashes
are in `target/rust/integration932/menu1368/landed.json`.

### Root menu above and below its trigger

Run `node menu_popup_motion.cjs --edges` from `tools/reference` and
`python -B tools/menu_popup_edges.py "$CLI" git "$REFERENCE"` from the root.
Use the suite name `menu_popup_edges` in an offline group review. The
`examples/menus/src/PopupEdges.rv` example puts an LTR and an RTL provider
on each edge. Each trigger uses the opposite local direction. Verify the
provider's alignment and the attached vertical edge separately. After
Escape, check the focused button's index and bounds among the four Actions
buttons. Reopen it and compare the same time points and thresholds as above.

Measure the panel, Arabic and Hebrew captions, F2 shortcut and disabled
caption. The bottom panel used to enter from 20 CSS px too high. The first
fix compared the stationary dialog with its anchor after layout. With
ordered placements, RMenu now reads the chosen side directly. A panel
opening above its trigger starts 10 CSS px below its resting position.

On the same working snapshot as the submenu review, the vertical edge
failures fell from 480 to zero. All 128 top trigger images were unchanged.
The strict comparison still reports 88 differences across 1,280 regions.
In 64 settled frames the painted F2 boundary differs by one device pixel
even though the logical x and width agree. The archive contains 32 cases,
1,200 steps and 256 frames per version. No new region exceeded its limit.

Keep the 64 settled F2 differences in the original report. All 256
`layoutBounds` measurements agree. During the transform, the drawn box
encloses the ink bounds in 192 frames. At rest (400 ms or 1 ms with
reduced motion), its edges snap to the nearest logical coordinates.
F2 text differs by at most one channel level.

On Ruvue `568fc9a` with Ruvis `b1aef65`, the renderer preserves the
fractional outer border and Rufluent raises the keyboard-focused row
above adjacent backgrounds. Match each command by its unique label and
verify its vertical position. The renderer now paints the first command
last while it has focus. Check the original caption, shortcut, focus
and return target on every opening.

The targeted replay cleared the 24 failed top-panel frames at 1×.
The original 5,952 focus ring pixels differed by at most two channel
levels. All 1,280 pixel regions passed, including the opposite edge and
reduced motion. The strict report still contains the same 64 F2 entries.
The first scoring attempt assumed paint order equaled row order. The
corrected scorer used the original trace and screenshots for all 256
frames. An independent offline review reproduced the results.

On Ruvue `247fc9b` and Ruvis `06a8e35`, the keyboard outline alone
paints above adjacent rows. The joint check with the multilingual
submenu reproduced all 256 root images pixel for pixel against the
previous capture. The 5,952 samples still differed from Chrome by at
most two levels. All 1,280 regions passed the pixel checks. The strict
report still flags the same 64 F2 boxes, with no new differences.
Match nodes by identity when comparing the two traces, since the
order of painted nodes changed.

Run `python -B tools/menu_focus_ring.py "$REFERENCE" "$NATIVE_CAPTURE"`
to isolate the original outline samples without rebuilding the host.
At 1×, check each top trigger at 100, 200 and 300 ms on open and reopen.
Use the reference label to locate the fractional edges. The two strips
contain 126 and 122 pixels per frame. Report any point above eight
levels separately from the full panel score and the settled F2 bounds.

### Resizing during root menu entry

Run `node menu_root_transition.cjs` from `tools/reference`. Use the printed
directory as an absolute path in `$REFERENCE`. From the workspace root,
run `python -B tools/menu_root_transition.py "$CLI" git "$REFERENCE"`.
The offline suite is `menu_root_transition`. It uses one
`examples/menus/src/PopupResize.rv` host for all 32 cases.

Use the Arabic and Hebrew commands in `EdgeActions.rv` with two providers.
Each trigger has the opposite local direction. Keep the width at 560
CSS px and change the height between 240 and 336 CSS px. The trigger
stays at y = 144. Start at both heights in light and dark mode at 1×
and 2×. Measure the same panel before and after each change at 0, 50,
100, 200, 300 and 400 ms, or 0 and 1 ms for reduced motion.

Require five identical browser images per frame. The panel must keep
the provider's horizontal alignment and continue the slide and fade
without restarting. Check the animation objects, direction variables,
time, opacity (within 0.00001) and the focus on the first command.
Escape must return focus to the original trigger. Require matching
logical edges within 0.0001 CSS px. Score enclosing physical paint
edges exactly and report them separately. For the panel, four label
slots and four text ranges, expand each crop by 4 CSS px and allow at
most 1% of pixels above 8 channel levels. Allow one level at the flat
panel sample. Keep all raw failures.

On Ruvue `1d7c771` and Ruvis `b7cc54b`, one Rust menu host ran
1,200 steps. All 128 paired height changes preserved the expected
placement and focus. Escape restored the correct trigger in all 32
cases. Across 256 frames, all 1,280 logical boxes and 2,304 pixel
regions passed. The flat samples matched exactly. The 1,024 text
ranges differed by at most one channel level. No full-frame pixel
exceeded eight levels. The native measurements cover the final image
at each simulated timestamp. They do not measure desktop presentation
between the resize and the next paint.

The strict report retains 64 physical F2 box differences at rest.
In the 32 ordinary and 32 reduced-motion samples, the renderer snaps
logical endpoints before scaling. The browser comparison encloses the
fractional rectangle at device scale. One horizontal edge differs by
one physical pixel in each sample. Every moving box matches. Offline
rechecking reproduced the original report, including those 64 entries.

### Root menu alignment near viewport corners

Run `node menu_root_transition.cjs --corners` in `tools/reference` and
`python -B tools/menu_root_transition.py --corners "$CLI" git "$REFERENCE"`
from the workspace root. Use the printed reference directory as an
absolute path. The offline suite is `menu_root_corners`.

Use the root resize checks above with the LTR trigger near the right edge
and the RTL trigger near the left edge. Both have opposite local direction.
Keep 96 CSS px between the two 96 px triggers and center them as a group.
At 320 px viewport width, each outside gap measures 16 px. At each sampled
time, resize to the next width in 372, 370, 320, 374, 370, 372 and swap
the height between 336 and 240. Reduced motion uses the first two changes.
Start from each height. Require the same two animation objects and first
item focus throughout, and the original trigger on Escape.

The panel measures 138 by 110 CSS px. Its 42 px overhang fits exactly at
width 372. Require start alignment at that width and above. Require end
alignment at 370 and 320. Test both sides of each resize against the same
logical, physical, pixel, color, opacity and stability limits as the root
resize check. Record each discrepancy separately.

Fluent UI React 9.75.0 first tries both alignments below the trigger,
then both alignments above it. The first alignment follows the provider.
Applying the previous viewport clamp to the measured anchors predicts a
16 px error in 64 frames and a 41 px error in 80 frames. These counts
come from geometry alone. No earlier binary was rerun.

With Ruvue `1d7c771` and Ruvis `b7cc54b`, a single menu host ran 32 cases
and 1,200 steps. All 256 frames matched the intended alignment and side.
All 1,280 logical boxes matched and all 2,304 regions passed. No full-frame
pixel exceeded eight channel levels. The 1,024 text ranges peaked at one
level. The strict result retains 64 settled F2 paint differences.

After strict scoring, run
`python -B tools/menu_root_bounds.py "$REFERENCE" "$NATIVE_CAPTURE"`
on either root resize suite to list retained and remaining issues. This
read-only check recognizes the measured F2 slot only at the final time
with a matching logical box, the exact snapped edges and a peak of at
most one. It fails on remaining issues and leaves the strict report intact.

## Navigation direction and density

From `tools/reference`, run `node nav_direction.cjs`. From the workspace root, run
`python -B tools/nav_direction.py "$CLI" "$RENDERER" "$NAV_DIRECTION_REFERENCE"`.
Use `--recheck "$NATIVE_CAPTURE"` to score all four profiles again without a build.
A nonzero result retains every difference above the thresholds below.

The example changes the Fluent provider from LTR to RTL and back. One column
inherits the provider direction. Two more columns keep local LTR and RTL.
Each column contains ten medium and ten small navigation rows. The provider
sets the physical padding and text alignment. Local direction determines
the leading edge for margins, text-only app entries, subitems, the category
arrow and selection markers. The compact icon entry uses 14 px for both its
leading padding and its gap. A text-only entry starts at 16 px in both sizes.

Use light and dark themes at 1× and 2×. Require five identical Chrome samples
per state and repeat an unstable profile at most five times. Require identical
native pixels after returning to LTR. Compare row, label, icon and visible
marker edges within 1 CSS px. Headings occupy a full row. The subitem group
clips its outside marker, so check the pixels there without assuming a visible
marker node. Check background and solid marker samples within one channel level.
Check each viewport, marker and row separately. Row crops extend 8 px horizontally
and 4 px vertically to include the outside marker in mixed directions. At most
1% of a crop may differ by more than 8 in any RGB channel.

On React 9.75.0 and Chrome 159, all 1,836 edge comparisons met tolerance after
the change. Rows exceeding the pixel threshold fell from 392 to 174 of 720.
All 12 viewports passed. The remaining differences are in text. Chrome used
grayscale where native rendering used subpixel antialiasing. Retain these
174 row results. Recheck this group when a renderer change addresses
the retained animation state.

The Ruvis `direction1285` diagnostic reproduced the two original light
theme opening frames. Six completed rotations still had a forwards fill.
Keeping the arrows at 180 degrees with a static transform and
`will-change` instead matched all 60 text runs at each scale. The full
frames then differed by at most 3 levels at 1× and 2 levels at 2×. This
diagnostic changes the animation state, so the original references and
thresholds still apply.

For the fully expanded fixture, retain the screenshot at time zero.
The initial group must be visible immediately, matching Fluent's default
presence behavior without an appear effect. The direction and category
motion fixtures use static templates. Recover source order by the unique
template index, since positioned content may paint after the other
columns. Reject repeated templates and require stable row identities
through both direction changes. In the bc48f74 / 79347462 run, the
initially transparent child rows accounted for 46 extra pixel failures
and all four restore failures. Starting open groups in their settled
style removed those 50 failures. The original 174 row failures remained.

## Tag direction and grouped regression checks

From `tools/reference`, run `node tag_direction.cjs`. From the workspace root, run
`python -B tools/tag_direction.py "$CLI" "$RENDERER" "$TAG_DIRECTION_REFERENCE"`.
Append `--recheck "$NATIVE_CAPTURE"` to verify a saved batch.

Switch one provider from LTR to RTL and back. Wait 300 ms after each change. Each
column has 18 tags, including dismissible, two-line and split-action tags. One column
inherits its direction. The other two keep local LTR and RTL directions. Local direction
orders the items. Provider direction controls physical padding, the alignment of the
second line in a dismissible tag, split corners and the dividing border.

Run light and dark at 1× and 2×. Require five identical browser samples for each
state. An unstable sample restarts that profile, up to six attempts. Compare each
state with its own reference. Browser layout must return exactly to the initial
geometry and the native first and last PNGs must match. Check 648 regions and
2,628 boxes across the four profiles. Check the stroke at the center of each
disabled secondary action's dividing border, including the mixed directions.
Allow 1 CSS px per edge and one RGB level at flat sample points. For the viewport and each tag with a 4 CSS px surround,
at most 1% of pixels may differ by more than 8 levels in any channel.

`tools/tags.py` runs each entry's four profiles as one matrix. The default suite
also runs the removal entry as a separate matrix. Keep both capture directories.
Use the first path printed by the tool with `--recheck`. Keep the same reference
and variant flag (`--compact` or `--controlled` when applicable). Replay verifies
the saved scenarios, trees, tag roles, history, removal actions and images without
starting another native host.

## Checkbox, radio, switch and select direction

From `tools/reference`, run `node choice_direction.cjs`. From the workspace root, run
`python -B tools/choice_direction.py "$CLI" "$RENDERER" "$CHOICE_REFERENCE"`.
Use `--recheck "$NATIVE_CAPTURE"` for a saved batch.

The checkbox example compares three columns under one provider. One inherits direction
and two keep their own `dir` values. Switch LTR → RTL → LTR and allow 300 ms for each
transition. Capture 15 rows per column, in light and dark at 1× and 2×. Require five
identical Chrome captures per state and exact restoration of the native initial frame.
Compare visible labels, required marks, indicators, transformed switch knobs, select
icons and transparent native inputs against the corresponding browser elements.
Allow 1 CSS px per edge and one RGB level on flat samples. For each control with 4px
surround and for the full viewport, at most 1% of pixels may differ by more than 8 levels.
Verify control roles, checked and mixed states, names and the selected option.

The provider sets the physical padding, input offsets and switch translation.
Local direction still orders the label and indicator. Above-label switches use the
local inline start for their bottom input. A compact input there can be narrower
than the root. Comparing just the painted track misses this case.

## Editor direction and sizing

Run `node editor_direction.cjs` in `tools/reference`, then run
`python -B tools/editor_direction.py "$CLI" "$RENDERER" "$EDITOR_REFERENCE"` at the workspace root.
Append `--recheck "$NATIVE_CAPTURE"` to compare a saved matrix without compiling it again.

The fields example uses three 300px columns. The first follows the provider. Two local
`dir` attributes keep the other columns LTR and RTL. Switch the provider from LTR to RTL
and back. Check required labels, search fields, editable comboboxes, spin buttons,
tag pickers and dropdowns at all sample sizes. The provider selects physical padding
and text alignment while the local direction controls item order. The combobox and
dropdown have a 250px minimum width and stretch in this column layout.

For light and dark at 1× and 2×, require five identical Chrome samples per state and
exact restoration of the initial native image. Allow at most 1 CSS px per edge for
the 612 rows and their measured parts, including separate TagPicker expand targets
and icons. Compare each row with 4px padding and the entire viewport independently.
At most 1% of pixels may differ by more than 8 RGB levels. Flat samples allow one
level. Check names, roles, values and closed states in the same tree captures.
This matrix covers resting controls. The individual examples cover interaction and focus.

The editor comparison records interior samples in `probes` and the two
background samples in `marginProbes`. Both use the same one-level limit.
The latter must lie outside the control and inside its existing 4 CSS px
margin. Neither changes the crop or its pixel budget.

A targeted recheck on the local Ruvue development build based on `4aeeb94`
with Ruvis `3bde6be2` retained all 16 previously flagged RTL medium and
large combobox regions at 2×. All 64 boxes matched. As a diagnostic only,
sampling one physical pixel lower in the native text area removed the
remaining differences in all eight medium controls. The eight large
controls still differed. Use the original coordinates for acceptance.

## Cards

### Provider direction and local layout

Run `node flow_direction.cjs` in `tools/reference`, then
`python -B tools/flow_direction.py "$CLI" "$RENDERER" "$FLOW_REFERENCE"` at the workspace root.
This separate entry in `examples/cards/src/Direction.rv` combines CardFooter actions,
TeachingPopoverHeader, Field validation messages and RatingDisplay stars, scores and counts.
The nested provider switches LTR → RTL → LTR. Columns inherit its direction, force LTR, or force
RTL locally. The provider mirrors physical styles. Flex order, clipping alignment and logical
margins also depend on the local writing direction. In opposing directions Fluent may overlap the
validation icon and text. Keep that case visible in the comparison.

Capture five identical browser frames per state, in light and dark at 1× and 2×. Require identical
initial and restored screenshots on each side. Check the 33 rows per state using the common
1 CSS pixel bound, 1 channel level for flat probes and 1% limit for pixels over 8 per region.
Check the entire input separately with the same 4 CSS pixel margin, including overflow from the
intrinsic grid track. Retain the root box check and compare the viewport as well.

The direction check and both `tools/cards.py` modes use one CLI matrix per entry. To verify
saved runs append `--recheck CAPTURE_DIRECTORY` to the original command. Keep `--choice` for
the selectable cards entry.

### Card preview and floating action direction

Run `node card_corners.cjs` in `tools/reference`, then run
`python -B tools/card_corners.py "$CLI" git "$REFERENCE"` from the root.
Use `card_corners` for offline verification. Check provider LTR, RTL and
the return to LTR against inherited and explicit LTR and RTL columns.
Compare first, last, only and horizontal previews. Measure the logo
against the preview and the floating action against the card. Require
the provider to select their opposite sides even under a local override.

Use five identical Chrome captures in each state, both themes at 1× and
2×. Allow one CSS px on each edge. Check the preview and logo interiors
within one channel level. Apply the 1% limit above eight levels to the
viewport, each card with 8 CSS px around it and each preview, logo and
button with 4 CSS px around it. Check focus, accessible names and exact
image restoration on return.

With Ruvue `721ff4a` and Ruvis `e35345f`, the four cases covered 48
steps and 12 frames. All 576 boxes and 288 interior samples matched.
Each return restored the original image. Across all frames 122 pixels
exceeded eight levels, with a maximum regional share of 0.073% rounded
up. No region or frame exceeded the limit.

### Card actions and selection

Capture `node cards.cjs` in tools/reference, then replay `python -B tools/cards.py CLI RENDERER REFERENCE`. Compare 14 settled states per light/dark and 1x/2x pair. Require exact group and button names, roles, focus and activation history. Limit card and button edge errors to 1 CSS px. For each card with 8px of surrounding shadow and each button with 4px of focus padding, allow at most 1% of pixels over 8 RGB levels. Check preview and logo flat samples within 1 level. Include a preview wrapped in a normal div to guard against accidental inherited negative margins.

The four configurations passed 251 steps each. All 560 measured boxes matched, including the wrapped preview case. The 56 frames passed the crop and sample limits with residual differences at outline corners. Save and Share use distinct history entries. This run covers static groups with independent controls.

### Selectable cards

Capture `node card_choice.cjs` separately and replay with `python -B tools/cards.py CLI RENDERER REFERENCE --choice`. Check all 18 states in each configuration. Require exact group and checkbox names, disabled and checked states, focus and ordered selection history, including repeated requests after rejection. Allow 1 CSS px edge error and at most 1% of pixels over 8 RGB levels in each card with 8px of surrounding shadow. Check flat backgrounds within 1 level. Report differences in keyboard activation of nested controls separately.

All four configurations passed 233 steps each. The 432 group and button boxes matched. No tested crop exceeded 7 levels per channel. The static suite peaked at 37 with at most ten pixels above 8 per crop. In the selection suite Enter requests a single change on the checkbox. Space yields two equal requests through native click and change. Enter on the nested Open button leaves the history unchanged, while a pointer click records only Open. The controlled card rejected all four requests. The additional targeting test below covers nested buttons and a custom floating action.

Run `node card_targets.cjs` in `tools/reference`. It checks the Chrome trace against `examples/cards/targets.json` before replay with `test -p rufluent-cards examples/cards/src/Targets.rv --scenario examples/cards/targets.json`. All 54 steps passed. The single hidden checkbox belongs to Targets. The pinned card omits its checkbox. Tab visits Targets, Child, Pin and Done in order. Pointer activation of the negative-tabindex button also selects its card. Pointer activation of the disabled button leaves history unchanged. The child button and floating Pin each record only their own action. This covers targeting and selection, without testing pixel parity in this fixture.

## Popovers

Capture with `node popovers.cjs` in tools/reference. Replay `python -B tools/popovers.py CLI RENDERER REFERENCE` for light and dark themes at 1x and 2x. Require five identical Chrome captures per settled state, exact button and group names, expanded, disabled, focus and action history. Check all four edges within 1 CSS px. In each button or surface box allow at most 1% of pixels over 8 RGB levels. Check the four surface padding samples within one level. Measure the exterior separately within 48 CSS px around the surface, excluding other controls. Allow at most 1% over 8. Preserve any failure including differences in the chained filter.

Under cli214 and Ruvis b763b3a the 16-step smoke scenario and four configurations of 135 steps passed. The 52 settled frames contained 312 matching boxes, including 28 surfaces. Exterior shadow deltas peaked at 2. Button and surface crops peaked at 26 with up to eight pixels over 8. Before the filter text phase and keyboard Escape fixes, the same gates reported 108 and then four failures.

Capture `node popover_navigation.cjs` and run `python -B tools/popover_navigation.py CLI RENDERER REFERENCE` against its output. Three separate sequences cover moving forward past Keep, moving backward from Review, and reopening via another trigger. Both terminal forward paths require no focused control before the next Tab. This audit uses the Fluent portal and the native offscreen host. It does not establish desktop window traversal, motion frame parity, automatic slide direction after flipping, custom triggers, arrows or controlled opening.

The navigation sequences passed 44, 34 and 58 steps, including both explicit null focus checks. The Cards page in Gallery opens Report tools, tabs to Export report, activates it with Space, restores focus with Escape and retains the action after switching pages. Four configurations passed 456 steps each.

### Popover control and arrows

Capture `node popover_control.cjs` and replay with `python -B tools/popover_control.py CLI RENDERER REFERENCE`. Require exact visibility, focus including null, trigger expansion and ordered requests on every step. Local, initially open and parent-controlled sequences include repeated rejection, external prop changes, pointer dismissal and keyboard activation.

Capture `node popovers.cjs --arrows` and replay `python -B tools/popovers.py CLI RENDERER REFERENCE --arrows`. Keep all original surface, exterior and control checks. Additionally check the rotated arrow bounds with 2 CSS px of padding, allowing at most 1% of pixels above 8 levels per channel. Use the independent Chrome bounds for this crop.

The entrance matrix uses `node menu_motion.cjs --popover` and `python -B tools/menu_motion.py CLI RENDERER REFERENCE --popover`. Apply the menu motion thresholds to the surface directly with zero inset. Require exact enclosing pixel edges, up to 1% of pixels over 8 levels in a 4 CSS px expanded crop, and at most 1 level of error at the flat sample. Check focus at every frame above, below and on reopening.

With CLI 222 and Ruvis 8a9ce98, the local, initially open and controlled cases passed 41, 23 and 113 steps. With arrows, all four configurations completed 135 steps each. The first implementation passed geometry, focus, surface and exterior checks but failed all 28 visible arrow crops. Replacing the Fluent pseudo-element with a child using the same polygon clip reproduced all 52 Chrome frames exactly in an independent browser check.

The same versions completed 416 entrance steps across eight configurations. Twelve samples failed, all at 100, 200 or 300 ms for below-start and its reopening in light mode at both scales. Their measured edge errors were zero. All reduced-motion samples passed.

The isolated native child-layer experiment used CLI 223 and Ruvis 25e5904. With a polygon clip, collapsing margins displaced the rotation center. Absolute positioning restored the common center and reduced the total count of pixels above 8 from 1,669 to 1,255. The original implementation had 687. All three versions still failed 28 crops. Keep the original version until the clipped child improves the comparison.

CLI 222 also passed the settled non-arrow matrix (four runs of 135 steps) and the three portal navigation sequences with manual dismissal enabled.

### Popover edge placement

Run `node popovers.cjs --edges` in `tools/reference`, then `python -B tools/popovers.py CLI git REFERENCE --edges` from the repository root. Use a 600 × 400 viewport, both themes, 1× and 2×. Require five identical Chrome captures for each state. Tab to each trigger, press Enter to focus Review and press Escape to restore focus. Check the placement, arrow center, gap and expanded state in the reference before comparing the native output. Details flips below the trigger. Status flips above it and aligns to its right edge in RTL. Share opens to the left in RTL and Options flips to the left at the right viewport edge in LTR.

Keep the existing arrow, control, fill, exterior and context thresholds. Require exact focus and semantics, at most 1 CSS px per layout edge and at most 1 level of fill error. Each rotated arrow crop includes 2 CSS px of padding and permits at most 1% of pixels over 8 levels in any RGB channel. Also check the crops expanded by 4 CSS px and the full frame. Sample after 500 ms with reduced motion.

With Ruvue `3dd1109` and Ruvis `d5f54fe`, all three native Rust matrices passed and offline scoring reproduced the original reports. Chrome 159 used Fluent UI React 9.75.0. The new edge reference is `target/rust/popover-edges-web-a8bFwO`. The receipt is `target/rust/integration932/pop1349/receipt.json`.

| Matrix | Steps | Frames | Matching layout boxes | Arrows | Arrow peak | Arrow pixels over 8 | Full-frame pixels over 8 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Popover edges | 428 | 52 | 240 | 16 | 9 | 1 | 65 |
| Popover arrows | 540 | 52 | 312 | 28 | 5 | 0 | 64 |
| Tooltip arrows | 92 | 24 | 112 | 16 | 5 | 0 | 0 |

The counts sum pixel occurrences across frames.

### Popover entrance at viewport edges

Run `node menu_motion.cjs --popover-edges` in `tools/reference` and `python -B tools/menu_motion.py CLI git REFERENCE --popover-edges` from the root. Freeze both browser animations and require five identical captures per sample. Check the slide and opacity against the shared easing curve, including the second opening of Options. Keep the existing motion thresholds for the panel. Separately score the rotating square in its Chrome bounds expanded by 2 and 4 CSS px, each allowing at most 1% of pixels above 8 levels in any channel.

Before the viewport subscription change, the same native host as the settled edge matrix ran 704 steps across eight profiles. All 160 untransformed layout boxes matched the final Chrome boxes. All 160 enclosing physical rectangles matched the animated bounds, and the flat fill samples differed by at most one level. In normal motion, nine Status or Share frames at 100, 200 or 300 ms failed 25 overlapping checks. Eight failures are in panel crops, eight in 2 px arrow crops and nine in 4 px arrow crops. The reduced motion profiles passed. Retain the original samples and thresholds under `target/rust/integration932/pop1350`. The targeted verification below records the fix.

#### Separate positioning and entrance motion

The `pop1360` trial used Ruvue `92faa30` and Ruvis `1cfa0da` with
the same eight scenarios, 704 steps, reference images and thresholds.
The trial kept the positioning transform on the moving surface.
It used `translate(0, 0)` at 1× and `translate3d(0, 0, 0)` above
1 dppx, matching Fluent's choice of positioning transform. The
entrance used the independent `translate` property without
`will-change: transform`. The first trial introduced visible changes
to the Review button, so the library kept its previous styles at that point.

| Check | Original capture | Trial |
| --- | ---: | ---: |
| Matching layout and enclosing rectangles | 160 | 160 |
| Failing panel crops | 8 | 80 |
| Failing arrow crops with 2 px margin | 8 | 0 |
| Failing arrow crops with 4 px margin | 9 | 0 |
| Whole-frame pixels above 8, summed across frames | 3,554 | 39,957 |

The 144 straight-edge samples from Status and Share had peak
differences of one at 1× and two at 2×. All flat fills were within
one level. Every normal-motion frame at 50, 100, 200 and 300 ms
failed the panel comparison. The other 80 frames were byte-identical
to their earlier native captures. The 32 Options reopen pairs and
20 pairs of normal and reduced-motion endpoints matched exactly.

Of 39,441 newly differing pixels above 8, 36,296 were in the central
56 × 18 CSS px text region. Another 3,122 were inside the surrounding
100 × 36 CSS px button region. The remaining 23 were outside both.
These counts use the Chrome panel center rounded to physical pixels.
The trial and its independent rescore agree. Keep the original
viewport scores and the working copy of the styles under
`target/rust/integration932/pop1360/stage` for the next targeted
check. See `handoff.json` in the parent directory for the input and
host hashes.

For a per-frame breakdown of the Review button, run
`python -B tools/popover_motion_delta.py "$REFERENCE" "$BEFORE" "$AFTER"`
on the two saved native captures against the same browser images. Use
the original capture as `BEFORE` and the trial as `AFTER`. Check the
capture hashes and all five stable browser samples before counting
pixels that newly exceed 8. The report separates the inner text region,
the rest of the button region, and the area outside it. It measures
changes at fixed coordinates and leaves the panel and arrow gates intact.

#### Clipped text and borders during entrance

With Ruvue `2bff9b8` and Ruvis `2df2592`, the same trial styles passed
all eight profiles on one new Rust host. The 704 steps used the original
browser images, coordinates and limits. Independent rescoring reproduced
the report. All 160 layout and enclosing rectangles matched. All 32
Options reopen pairs and 20 normal/reduced endpoint pairs matched exactly
within each renderer. The 25 original failures and the 80 trial panel
failures cleared.

| Region | Pixels over 8 summed across frames | Highest percentage in one crop |
| --- | ---: | ---: |
| Panel with 4 px margin | 571 | 0.0933% or less |
| Arrow with 2 px margin | 4 | 0.25% |
| Arrow with 4 px margin | 4 | 0.1737% or less |

The regions overlap. The Review text region peaked at 2 with no pixels
above 8. Across full frames, 575 pixels exceeded 8. Of those, 27 were
new relative to the original run, all at 2×. Four were in the button
surround and 23 outside the button region. Ten flat samples went from
an exact match to a difference of 1 in the trial and remained there.
Keep those coordinates in `pop1362/extra.json`.

The library now uses the verified styles in `RPopoverSurface.rv` and
`popover.css`. The layout engine positions the panel. The identity
transform on that same element preserves Fluent's choice of 2D or 3D
positioning while the independent translate property animates entrance.
The shared stylesheet also affects AvatarGroupPopover, InfoButton and
TeachingPopoverSurface. Their visual checks belong to the later integrated
review. This run covered only the Popover edges example.

### Resizing an open Popover

Use `node popovers.cjs --resize` and `node popovers.cjs --resize-motion` in `tools/reference`. Replay each reference with `python -B tools/popovers.py CLI git REFERENCE` and the matching flag. Append `--recheck RUN` for offline scoring. At 400 CSS px height, open Options at width 600 and change the width to 800, 760, 600, 800 and 600. Close, change to 800, reopen and close again. Check focus, side, gap, arrow center, the existing pixel and layout limits, and exact RGB identity when returning to the same open state. Check that Chrome creates only one pair of entrance tracks per opening. With ordinary motion, compare native frames immediately after each open resize and at 100 ms to the settled image at 500 ms.

Before the fix, the panel moved but the arrow retained its old side. The reduced motion capture failed 18 crop checks in the light theme. The additional return check caught four changes across both themes. With the viewport subscription, both profiles passed on one native host using Ruvue `3dd1109` and Ruvis `d5f54fe`. Across both themes and scales, 504 reduced motion and 604 normal motion steps covered 120 reference frames, 592 matching boxes and 56 arrow crops with peak error 2. All 32 return pairs and 40 extra motion samples matched exactly within each native sequence. Each mode retained 112 full-frame pixels over 8 across its 60 captures, within the existing limits. See `target/rust/integration932/pop1351/receipt.json`. This does not cover scrolling a trigger without changing the viewport.

### Scrolling an open Popover

Run `node popovers.cjs --scroll` in `tools/reference`, then `python -B tools/popovers.py CLI git REFERENCE --scroll` from the root. Use `--recheck RUN` for offline scoring. The Scroll example uses two independent vertical scroll containers. Keep the viewport at 600 × 400 CSS px and send wheel deltas in CSS pixels. Check the scroll positions and trigger positions in Chrome, including movement in the other column. Require the centered LTR and start-aligned RTL panels to flip, preserve the arrow gaps of 8 and 6 CSS px respectively, keep focus on Review and restore the trigger on Escape.

Compare on-screen bounds, including scroll offsets. Apply the existing layout, fill, shadow and pixel limits to each frame. Check each arrow with 2 and 4 CSS px of padding. Require exact RGB restoration at six pairs of equal scroll positions per profile. The samples use reduced motion and a 500 ms settle after each input. They cover fully visible triggers and do not establish behavior during kinetic scrolling or when a trigger is clipped.

With Ruvue `3dd1109` and Ruvis `d5f54fe`, the initial run matched all 264 visible boxes but retained the opening arrow direction. The two arrow crops failed in 26 frames each and six overlapping panel crops also failed. After adding ancestor scroll subscriptions, all 58 checks passed with the same reference and limits. All four profiles completed 508 steps in total. Only the 32 frames with a flipped arrow changed. Across 76 frames the 56 arrow crops had a peak channel error of 5, all 24 return pairs matched exactly and the flat samples matched. Of the original 6,845 pixels above 8 levels, 224 remained within 6 CSS px of the Review button corners. Both captures reproduced their original scores offline. The regional checks retain all of those pixels. The records are in `target/rust/integration932/pop1353/receipt.json`.

## Tooltips

### Arrow placement

In `tools/reference`, run `node tooltip-direction.cjs --arrow` with
Fluent UI React 9.75.0. At the root, run
`python -B tools/tooltip_arrow.py CLI git REFERENCE`. Capture five stable
images per state at each combination of light and dark themes and 1× and
2× pixel ratios. Use the arrow's rotated bounding rectangle from Chrome
as an independent crop. Check it both by itself and with 4 CSS pixels
of padding. Apply the same limit to each crop, each trigger and tooltip
and the exterior. At most 1% of pixels may differ by more than 8 levels
on any RGB channel. Allow 1 CSS pixel per layout edge. Require exact
accessible names, descriptions, focus and visibility.

The first trigger forces a flip below the anchor. Continue with Tab to
an inverted tooltip above its trigger, a right-aligned RTL hint below
its trigger and a short right-side hint where the rounded corners
limit vertical travel. Escape must leave focus on the last button.

The intermediate implementation in `target/rust/integration932/tip1346`
translated an extra wrapper around the rotated square. Its 112 button
and tooltip boxes matched, but six arrow crops failed. The 24 complete
frames had 63 pixels above 8. The Chrome-only comparison in `equiv.cjs`
also changed edge coverage under translation. The separate `direct.cjs`
experiment positioned the rotated element using physical insets and kept
all 16 visible states within two RGB levels.

The integrated run in `tip1347` used Ruvue `3dd1109`, Ruvis `d5f54fe`
and the same `tooltip-arrow-web-kkTTmL` captures. It passed all 92 steps
in four jobs. All 112 button and hint rectangles matched exactly.
The 128 regions include 16 arrow crops. Peak channel error was 5 across
the regions and no pixels exceeded 8 in the 24 full frames. The tests
do not cover moving the open anchor, clipping across scroll containers
or an overlapping transformed trigger.

The default text now uses an explicit text node alongside the optional
arrow. The same generated library passed a no-arrow check using the
light 1× direction reference. All 120 boxes in 13 frames matched with
no pixels above 8. See `tip1347/default.json` for this separate control.

### Arrow placement after scrolling and resizing

Run `node tooltip-direction.cjs --reflow` in `tools/reference`, then
`python -B tools/tooltip_reflow.py CLI git REFERENCE` from the root.
Add `--recheck RUN` to score a saved capture. Use one four-profile matrix.
Check five equal Chrome screenshots after settling at each state.

Keep focus on Share while the RTL pane scrolls to 80, 176, 80 and 0 CSS px.
The arrow must point up at the button when its top reaches 24 CSS px.
After Escape and Tab, keep focus on Save while resizing from 600 to 800
and back to 600 CSS px. Check the 10 CSS px gap on both axes, the flipped
edge, the accessible descriptions and Escape dismissal. Compare the visible
trigger bounds after scrolling and the settled tooltip layout. Apply the
arrow placement limits above and require exact RGB restoration at all
three pairs of repeated positions per profile. Check both flat fills
6 CSS pixels inside the horizontal edges at the vertical midpoint,
with at most one level of error. Compare the center of the native
arrow square with the center of the rotated Chrome box to within
1 CSS pixel per axis. These checks cover fully
visible buttons under reduced motion. They do not exercise partial clipping
or changes in layout unrelated to scrolling or resizing.

The original capture in `target/rust/integration932/tip1354` had
13 overlapping crop failures across seven frames. The dark 1×
horizontal flip stayed within the pixel budget even with the arrow
on the wrong edge. Checking the saved geometry independently identified
all eight flips, including that frame. The arrow missed vertically by
26 CSS pixels and horizontally by 93.46875 CSS pixels. Keep the initial
report and the additional center checks separate.

On Ruvue `3dd1109` and Ruvis `d5f54fe`, sharing the Popover placement
watcher changed only those eight frames. Across 172 steps and 44 frames,
all 120 visible boxes and 32 arrow centers matched exactly. The two
flat samples per hint matched and all 12 pairs of return frames had
identical RGB on each side. The number of pixels above 8 levels fell
from 1,406 to zero. Peak error was 5. The offline archive independently
checked 152 regions, with 25,091 differing pixels across 27,200,000
pixels in the full images. The Popover scrolling control retained all
76 native PNG hashes. See `target/rust/integration932/tip1355/receipt.json`
and `offline.json` for the measurements and capture identities.

### Multiline content in both reading directions

Run `node tooltip-direction.cjs` inside `tools/reference`, then
`python -B tools/tooltip_direction.py CLI git REFERENCE` at the root.
Use paired LTR and RTL providers, mixed-script text, an unbroken identifier,
an inverted start-aligned hint and a heading with supporting text.
Require five equal Chrome frames per state in light and dark at 1x and 2x.
Match focus, accessible names, descriptions and visible roles exactly.
Allow at most 1 CSS px error on each edge and at most 1% of pixels above
8 RGB levels per button, visible tooltip, formatted text block and exterior.
Also check each box with the 4 CSS px focus margin. Keep Escape dismissal
and reverse navigation in the same keyboard sequence.

The first native layout in `tip1344` used an automatic width. It narrowed
the mixed-script hint to 220.34375 CSS px against Chrome's 240. This moved
its left edge from 408 to 428 in RTL. Across the four profiles 28 tooltip
regions failed. The 40 visible tooltip crops contained 92,696 pixels above
8. The two formatted blocks already fit their content at 123.84375 CSS px.
Keep the captures and original 600 ms scenarios under
`target/rust/integration932/tip1344`.

The final stylesheet uses `width: max-content` with a 240px maximum
and `overflow-wrap: break-word`. The run in `tip1345` used the same
`tooltip-dir-web-EYn4cU` reference. After entering a closed hint the
scenario advances 282 ms, including the default 250 ms delay. Direct
switches and Escape advance 32 ms. All 480 boxes in 52 frames matched
exactly. The 40 visible tooltip crops had a maximum channel difference
of 1, with no pixels above 8. This covers a noninteractive two-block
slot with a plain-text equivalent. Arrows and custom mount points remain
outside this check.

The combined archive in `target/rust/integration932/tip1345/receipt.json`
includes both the direction and short-text suites. The first archive
attempt rejected the short-text scorer's per-frame report. The verifier
now checks that entry against the ordered screenshot names and the
direction entry against the ordered job IDs. Rescoring the original
captures verified 100 frame pairs and 700 regions. Across 72,800,000
pixels, 65,108 differed and none exceeded 8 RGB levels.

### Timing and relationships

The short text comparison runs all four profiles in one native test
matrix. Use `git` as the renderer argument for the locked dependency.
Append `--recheck CAPTURE` to either tooltip comparison to score saved
evidence without invoking a compiler. Keep the original trace, pin
receipt, scenarios and reference files together.

Run `node tooltips.cjs` from tools/reference, then `python -B tools/tooltips.py CLI RENDERER REFERENCE`. Require five matching Chrome frames per state. Compare button names, descriptions, focus and visible tooltip identity exactly. Each edge may differ by at most 1 CSS px. In each control, tooltip and remaining viewport separately, allow at most 1% of pixels with a channel difference over 8. Verify the 250 ms default delay at 249 and 250 ms separately from settled frames.

Run `node tooltip_timing.cjs` for a separate Chrome clock check. The first show and hide occur at 250 ms, switching directly between triggers shows the next tooltip by 16 ms, and Escape prevents a delayed reopening. Replay `examples/tooltips/test.json` to check these timings with role-specific assertions, including the case where a button and tooltip share a name.

Chrome 159.0.8154.113 with Fluent UI 9.75.0 captured 12 states per configuration. The first native run lost the tooltip at step 78 when the pointer moved into its content. Correcting the pointer move target preserved hover and exposed 20 visual failures. Opting into device-pixel positioning reduced this to four, then correcting bounds alone left ten failures. Using the same physical origin for glyph positioning and bounds resolved all ten.

CLI 229 and Ruvis 53f7c8e passed 46 timing and focus steps and four runs of 119 steps. Across 48 frames all 192 trigger and button boxes and 28 tooltip boxes had zero edge error. Peak RGB differences were 1 inside the tooltip and 2 in buttons and the remaining viewport. This covers text content, the three relationships, two placements and inverted appearance. That run did not cover arrows, custom mount points or rich content.

The grouped replay of `tooltips-web-nLJFfF` on Ruvue `3dd1109` and Ruvis
`d5f54fe` passed 476 steps, including all 220 boxes at the original
coordinates. The maximum channel difference inside them was 2.
The offline review reproduced the full report for `tooltips-0ruxw8_p`.

Gallery passed four runs of 464 steps on CLI 227 and Ruvis 46fbacf. All 92 previous captures retained their hashes. The four new tooltip captures exercise the delayed reveal, followed by Escape and Space on Save report. The dedicated matrix above used the later glyph correction and was repeated with the local Ruvis main checkout.

### Tooltip visibility requests

Capture `node tooltip_control.cjs` and run `python -B tools/tooltip_control.py CLI RENDERER CONTROL_REFERENCE TOOLTIP_REFERENCE`. The second reference is from `tooltips.cjs`. Require the exact request history at each state, visibility, focus and accessible descriptions. CLI 232 with Ruvis ab07581 passed 35 local, 41 initially visible, 101 controlled and 35 switching steps. The original initially visible hint failed before the anchor had layout. Replacing a tooltip previously omitted the close notification at step 32. The final version also passed all 46 timing and focus steps and the four 119-step comparisons.

## Modal dialogs

From tools/reference capture `node dialogs.cjs`. Require five identical Chrome captures per state, exact focus and ordered requests, dialog role, modal state, title association and heading level. Compare visible surface and button edges within 1 CSS px. In each visible control, surface, title, content, action row and remaining viewport independently allow up to 1% of pixels with a channel error over 8. Sample the backdrop within one level. Preserve any failed regions.

Run `python -B tools/dialogs.py CLI RENDERER REFERENCE` on the settled captures.

In every settled dialog profile, check each visible region twice. Keep the
original crop and also expand it by 4 CSS px on each side, clipped to the
viewport. Each crop has its own 1% limit for RGB channel differences over 8.
The exterior mask still uses the original rectangles. Duplicate region names
invalidate a frame. Use `--recheck CAPTURE_DIRECTORY` to score the same
native images again with their saved actions, CLI and dependency receipt.

For action layout replay the resize matrix with `--actions` for simultaneous start and end groups and `--fluid` for a start group spanning the row. Compare every group separately and require the first action to retain focus through all viewport changes. Keep the same geometry, color, crop and restoration checks.

For the optional title action add `--title-action` to both commands. Require the action to be a separate button outside the heading. Verify the accessible dialog name, heading identity, initial focus, tab order, dismissal and the settled geometry and pixel thresholds.

For long content add `--scroll` to both commands. Compare 520 and 320 CSS px heights, a 100 px wheel delta, both scroll limits, Tab, Shift+Tab and Escape. Require the browser focus and ordered requests and the settled thresholds on visible regions, including the scrolling content. Preserve offscreen geometry findings separately.

For the software renderer update, the targeted check used only the
light 520 px cases at 1× and 2× from the existing `Long.rv` scenario and
the Y7xMD2 browser reference. Ruvue `1c12c27` with Ruvis `1e48f52`
ran 152 steps in one native host. The 126 regions passed and all inspected
edges matched. Scrolling changed only the content. Returning to the top
restored identical RGB pixels at each scale. The only full-frame differences
above eight levels occurred after Escape at 2×, in ten pixels inside
x = 667–670 and y = 107–109. The peak was 41. These points remain in the
comparison. The short viewport and dark theme were outside this check.

For viewport changes add `--resize` to both commands. Keep the modal mounted while resizing through 481/480 and 360/359 CSS px, include a narrow wrapping case and return to the original size. Apply the settled per-region thresholds at each size and require unchanged request history, Cancel focus and heading association.

Use `--rtl-resize` for the same ten sizes with a right-to-left provider.
Check the browser's left padding and transparent border at the short-screen
breakpoint. Require the same edge, semantic, pixel and restoration checks.

RTL resize run 1335 compared 6oSwG0 with sjtpf0c7 on Ruvue 247fc9b and
Ruvis 06a8e35. All 240 measured boxes matched across 448 steps and 40 frames.
At 480 px wide the title's left inset changed from 25 to 24 CSS px as height
fell from 360 to 359. The right inset stayed at 25. All 360 crops and their
expanded regions passed. The title matched exactly. The surface had 489
pixels over 8 across the run with a peak of 66. Of those, 361 were on
the second line of the body at 240 × 520 and 2×. The remaining 128 were
on Cancel at 1×. The exterior peaked at 2.

For alert mode add `--alert` to both commands. Keep the same tolerances, require the AlertDialog role and check that backdrop clicks leave the alert open without a close request. Check Tab, Escape and the subsequent outside action separately.

For initially open, controlled and nested requests, run `node dialog_control.cjs` and replay with `python -B tools/dialog_control.py CLI RENDERER CONTROL_REFERENCE`. Require exact visibility, focus including no focused element, and request history at each step. The native initial implementation also closed the outer dialog when activating More. The revised handler checks the composed path for a nested dialog before acting. An earlier inner backdrop click restored More instead of clearing focus at step 89. The explicit per-layer backdrop policy clears focus and retains outer modality. The outer dialog ignores an Escape request while no element has focus.

CLI 233 and Ruvis 045d85e passed 528 settled steps across 56 frames and 174 controlled and nested steps. All 224 measured boxes matched. Title and content crops matched exactly. Surface crops had at most eight pixels over 8 and a peak channel error of 20. The earlier Chrome run X0eXSb was unstable at light-2 frame 4. Run 4lBNfE waits 500 ms before checking stability and retains five matching samples per state.

CLI 242 with Ruvis f28c825 passed all 616 alert steps against 2cz4Nj. All 272 measured boxes in 64 frames matched. The 17-step role switch on a mounted surface retained the focused button, modal state and heading ID through Dialog, AlertDialog and back. The ordinary modal rerun passed all 528 steps and 224 box checks.

The resize comparison Ebdd1W passed 448 steps and 240 measured boxes across 40 frames with CLI 242 and Ruvis f28c825. Maximum edge error was zero. The first and last frames were identical in each renderer at each theme and scale. At 240 px the content wrapped and the actions retained their full available width. The earlier CmjLHT fixture let the background log overflow at 240 px. Both examples now wrap the background row. The mQDXAj dark 2x capture at index 8 was unstable and excluded. The final capture waits 800 ms after each viewport change and checks all five samples.

In the long report fixture, verify that scrolling changes the frame and returning to the original view restores identical RGB pixels. At height 520 all changes must stay inside the content. The earlier MxR5V6 capture had an unrelated document scrollbar because the host page used a fixed height. Y7xMD2 uses the viewport height in both implementations. CLI 242 and Ruvis f28c825 passed 304 steps at 520 px with no geometry error. All four 320 px runs failed at step 5 because the focused action was outside the visible surface.

With CLI 244 and the scroll-navigation candidate, all 608 scenario steps passed and measured edges matched. At 520 px, content scrolled from 0 to 100 to 180 and back to 0 without moving the header or actions. At 320 px the surface opened at scroll offset 388, returned to 0 on a reverse wheel and scrolled to 388 on Tab. All eight configurations restored the starting frame. The 320 px visual comparison still failed in 151 overlapping regions. At 1x the first five visible lines had 2157 colored pixels in Chrome and zero in the native rendering.

The two action layouts use one CSS grid and the same action component. The split reference ZIJMpr retains Help at the start and Cancel and Save at the end. WXIvk7 uses a single start group spanning all three columns. The earlier WMEaqq and kDqxgc captures failed the five-frame stability requirement and were retained for diagnosis. In the native layout an automatic minimum on the flexible content row placed Cancel at y=645 instead of 465 in the long report. An explicit `minmax(0px, 1fr)` lets the row shrink so that scrolling stays inside the content.

CLI 245 and Ruvis 88e9c66 passed 488 split and 448 fluid steps. The complete rerun included 448 viewport, 608 scrolling, 528 ordinary, 556 title action, 616 alert and 17 role change steps. All 1812 measured boxes matched across 352 frames. The 272 pre-existing scenario images were byte-identical to the earlier native captures. These image comparisons measure regressions separately from the Chrome thresholds.

Gallery preparation exceeded the inherited style limit on the avatar with CLI 245 and the tab indicator with CLI 247. CLI 248 grouped viewport changes independently of motion preferences while preserving the 8192 limit. The native Gallery passed the 31-step Cards, Report tools and Review changes sequence. This targeted replay did not repeat the full four-configuration Gallery run.

The extended vxTWSY trace also opens a dialog on first mount without activating a trigger. CLI 236 and Ruvis 045d85e passed the 79 controlled and 95 nested steps. The initial dialog focused Toggle, cycled to Close and back, then cleared focus on Escape without an opening request. At step 24, the next Tab focused Open in the native host and Allow in two independent Chrome runs. A separate native probe confirmed Open followed by Allow. The extended G0H2u6 comparison uses pointer movement, press and release for outside clicks, including blank space. CLI 238 with Ruvis 598db20 passed the initial and action paths (81 steps each), controlled (79), nested (97) and triggerless (30). A separate probe confirmed that Tab after triggerless dismissal reaches Allow and then leaves the window. The four settled 132-step runs also passed.

The earlier reverse run failed at step 24. See Initial dismissal and sequential focus for the retest. After initial Escape, Shift+Tab reaches Open with inline HTML source order and Allow through the Fluent portal. The earlier native implementation reached Allow in reverse but failed both forward cases. Keep both directions under test.

For motion run `node dialog_motion.cjs` and replay with `python -B tools/dialog_motion.py CLI RENDERER MOTION_REFERENCE`. Seek all three Fluent animations together. Compare both themes and scales, full and reduced motion, on enter, exit and reopen. Require exact enclosing physical edges, at most 1% over 8 per channel in a surface crop expanded by 4 CSS px, and a maximum channel error of 1 at the flat panel and backdrop samples. Check focus during motion. At the final exit timestamp the browser is paused before removal. Verify dismissal and restored focus separately after finishing the animation.

The Gallery passed 481 steps in each of four configurations with CLI 233 and Ruvis 045d85e. Each configuration includes 25 screenshots. Compared with the preceding 24 views, only cards, cards-share, tooltip and popover changed on the page that gained the dialog trigger.

CLI 244 with Ruvis 88e9c66 cleared the 151 overlapping pixel failures by retaining subpixel text on opaque independently scrolling layers. The final Y7xMD2 run passed all 608 steps, including the return-to-start checks. The title action EVmkcP passed 556 steps. The dialog and heading both retained the name `Save changes?` and the separate Close button received focus before Cancel and Save. All 56 ordinary frames and 56 long-content frames were byte-identical to their respective pre-slot native captures.

At the time of the CLI 236 comparison, the public dialog opened and closed immediately. The isolated CSS animation candidate passed all 344 interaction steps against 8C8qCU with CLI 236 and Ruvis 045d85e. CLI 233 missed the reduced duration on eight opening and reopening frames. CLI 236 passed all 24 reduced-motion frames. The 60 normal-motion frames retained identical metrics across both runs. All 36 intermediate crops still exceeded the pixel limit despite matching enclosing edges and flat colors within tolerance. That comparison failed. See the later CLI693 Dialog scaling retest for the new implementation.

## Persona acceptance

Capture six sizes across single-line, four-line, centered leading text, stacked
and presence-only variants in both themes at 1x and 2x. Require stable frames,
matching names and image roles, and a maximum edge delta of 1 CSS px on
measured boxes. In each cell and each text or image crop, at most 1% of pixels
may differ by more than 8 in any RGB channel. Record failures separately.

Run `node personas.cjs` from tools/reference, then run
`python -B tools/personas.py <cli> <ruvis-crate> <capture-directory>`
from the repository root after preparing rufluent and rufluent-personas.

With CLI 255 and Ruvis 3f0f58d, VIuJvV passed 132 steps across four configurations.
All 120 image boxes matched exactly and all 504 crops met the pixel limit.
Each independent run produced identical native screenshots. On 88e9c66
the stacked 20px avatar still had 33 pixels above tolerance in each 1x theme.
Two nested flex centering operations had moved the first glyph across a
subpixel boundary. The separate PresenceBadge regression passed all 1,188
regions after its SVG wrapper switched to flex layout. The Persona matrix
does not cover wrapping, combined avatar and status, or interactive slots.

## Gallery regression before Persona

CLI 248 and Ruvis 88e9c66 passed 481 steps per configuration. All 100 native
screenshots matched the earlier CLI 233 and Ruvis 045d85e run byte for byte.
This comparison covers the existing Gallery pages only.

## Persona overlays and slots

The Persona badge matrix uses the same thresholds, including a separate crop for each badge. Check five statuses in six sizes, four text slots, and an explicit avatar label.

Pass `--badges` to both reference and comparison commands in the Persona
section. The example uses all four named slots. The secondary slot must
override an explicit fallback prop, while the last two slots have no props.
The original layout matrix remains available without the flag.

CLI 258 and Ruvis 2a6056a passed dtUngA (840 crops) and VIuJvV (504 crops).
Both runs covered four configurations of 33 steps with zero image edge
error. Peak channel differences reached 36 and 45 respectively. The
unmasked comparison had 240 failing crops. The first masked build had 138,
including offline badges picking up the avatar palette. Scoping the palette
to the face and rendering text with grayscale coverage inside the radial
mask cleared those differences. The separate CBPWJa run passed 260 avatar
regions after the icon wrapper became a flex container. Its prior 20 failures
were confined to the default person icon.

The badge matrix uses explicit avatar labels. Chrome's accessibility tree
also exposed the name followed by the status when no label was supplied.
The tested overlays use initials on circular avatars. See the photo comparison below for custom badge icons and RTL layout.

The updated Gallery ran 490 steps in each of four configurations with CLI
258 and Ruvis 2a6056a. It captured 112 screenshots. Only the three existing
typography views changed per configuration relative to the preceding
Gallery run. The new Grace Hopper example changed its accessible name and
badge on Space, then restored the original name and avatar pixels on Enter.

## Persona photos and direction

Use the original Persona edge and pixel thresholds for every cell, avatar,
badge and text line. Measure all six sizes with a wide four-band photo,
default and custom presence glyphs, and both writing directions. Check
that the image is loaded, the center crop preserves the two inner bands,
and the badge is in the lower trailing corner. Include an initials-only
control in each row. Keep all failures in the report.

Run `node personas.cjs --photos` under tools/reference and pass the
resulting directory to `tools/personas.py` with the same `--photos` flag.
The reference uses the actual badge diameter for the custom SVG. The
first capture 5bH3jN used percentage sizing on an unconstrained SVG.
Its glyphs covered the photo samples and the source-color assertion
rejected that capture. The replacement YLxy8V retained the same thresholds.

CLI 264 with Ruvis 2a6056a passed all 132 scenario steps, 120 avatar
boxes with zero edge error, and both band colors in each of 96 photos.
The original shared mask produced 120 failing crops. Applying independent
masks and a photo background reduced that to 116, split 33/27/30/26
across light 1x/2x and dark 1x/2x. Only avatar and badge regions failed.
The independent CBPWJa avatar regression passed all 260 regions.

Use `--rtl` on both commands for the initials-only RTL baseline. The
reference verifies that Ada Lovelace produces LA and that badges are
anchored at the lower left. Explicit initials retain the supplied order.
On Ruvis 347a00c the corrected SVG cover and masked corner coverage left
one failing photo badge in light 2x. Matching RTL initials under the
image cleared it. The separate RTL control still had ten failing avatar
crops at 2x because flex centering rounded from the left in both directions.

With CLI 264 and Ruvis 6f051e1 the four software-rendered matrices passed
528 steps, 480 image boxes with zero edge error, and 2,784 crop checks
under the original thresholds. The references were sHYSwr (RTL, 840),
YLxy8V (photos, 600), VIuJvV (layout, 504) and dtUngA (badge slots, 840).
All eight new native captures matched the independently built runs.
GPU rendering and arbitrary user-supplied badge layouts remain unverified.

## MenuItemSwitch acceptance

Compare menu selection, checked state, disabled behavior, callbacks,
keyboard navigation, and direct pointer interaction with the indicator.
Apply the menu thresholds to every row and independently to the 40 by 20
indicator. At most 1% of each region may exceed 8 RGB levels. Preserve
the existing flat color, stable capture, and geometry checks.

Run `node menus.cjs --switches` from tools/reference and
`python -B tools/menus.py <cli> <ruvis-crate> <capture-directory> --switches`
from the repository root. For Switches.rv, SwitchDetails.rv, Choices.rv
and ChoiceDetails.rv, check the complete ordered
`checkedValueChange` arguments after every action against the browser event
history. Also check the callback's `data-history` on `#settings` using
`assertDataAttribute` after every action, including before the first change.
PersistChoices.rv checks that same attribute against the full interleaved
history of selections and link activations. Keep diagnostics out of the
rendered page. Apply the same 1% pixel limit to the whole frame in addition to
the individual rows, panel, and indicator regions. Use `--reuse-fixture DIR`
to verify an unchanged controlled capture from the same CLI and renderer
instead of running those steps again. Supply the same directory when
rechecking a split capture. The report records that directory separately.

XkFrZq with CLI 267 and Ruvis 6f051e1 passed
the 277-step replay and 28 controlled steps per configuration. The initial
640 measured boxes matched exactly. The strict comparison failed for
262 indicator regions and 88 enclosing regions. Those overlapping regions
are counted separately. Both switch references use reduced motion.

Use `--switch-details` in both commands for the multiline variant. Capture
dr4fRP includes an icon column, a two-line caption, a shortcut and a trailing
switch. Compare each slot separately under the same 1% limit for pixels
whose channel difference exceeds 8. The switch replaces the leading mark
with a trailing track and the radio rows retain their leading marks.

Ruvis 970b5c9 corrected the closed arc of the thumb. All indicator regions
passed. The original sample retained 64 failures in Tags and List at 1x.
The multiline sample had 104 overlapping failures at 1x, including 40
Icons caption regions. Both samples passed at 2x.

Ruvis ea1712f cleared the plain sample and left 18 overlapping failures in
the multiline List caption, shortcut and row. With 7d27d76 and CLI 267,
both samples passed all four configurations. Each sample covered 640 boxes
with zero geometry error, 264 track crops and 1,220 replay steps including
controlled updates. The multiline sample added 1,232 slot comparisons.
The existing choice-details fixture OxvUq6 also passed all four configurations.

For ordinary motion use `--switch-motion` in both commands. With focus on
Tags, Space turns the switch off and then on. Freeze the seven CSS transitions
in Chrome at 0, 50, 100, 150 and 200 ms each way. Advance the native clock
by the same intervals after a 400 ms menu entrance. Apply the same track,
row, panel, fill and geometry checks as the reduced-motion case. Capture
9gbBKz on CLI 267 and Ruvis 7d27d76 completed 480 steps with zero geometry
error. It failed 83 comparisons, including three track crops and 80 row or
panel crops. Keep this result separate from the settled captures.

Although each frame passed the five-capture stability check, independent
Chrome runs differed at the first frame. The recorder now waits for the
pause, seeks to 100 ms for two animation frames and seeks back to zero.
The verifier requires the central 16 by 16 CSS pixels around the thumb to
match the preceding settled position at both starts. This rejects 9gbBKz
at light-1 off0. Independent runs pX7JGV and mSoBMZ produced identical
sets of 52 PNGs and four JSON files. To reproduce, run the capture twice
and compare the top-level files by name and bytes.

CLI 267 with Ruvis 6991b0e passed both stable captures, XkFrZq and dr4fRP.
Across one ordinary motion run and both reduced-motion fixtures, the four
configurations completed 2,920 steps with 1,596 exact layout boxes and 660
passing indicator regions. All three hosts produced byte-identical native
screenshots for the 52 ordinary-motion frames. Browser comparisons still
use the original thresholds. These transition captures use the default
thumb. The separate `menu_selectable` direction suite covers custom SVG
indicators in settled checked and unchecked states.

The Gallery run used CLI 267 with Ruvis 6f051e1, before the renderer
changes above. All four configurations passed 500 steps each, including
hiding and restoring the counter. Against the previous w60p43j1 run,
100 of 112 screenshots were byte-identical. Only photo, menu and submenu
changed in each configuration. This is a native regression comparison.

### Submenu triggers

The legacy RMenuSubTrigger corresponds to MenuTrigger with MenuItem.
It adds no named React export. With CLI 276 and Ruvis 6991b0e, replay
6U0kBv using tools/menus.py --nested and dm6js3 using tools/menu_search.py
--hover. The four configurations passed 154 nested, 28 standalone and
59 hover steps each. The 404 nested boxes matched exactly. Standalone
checks cover expansion, repeated rejected changes, cancellation, disabled
focus, the custom indicator slot and Escape. They do not compare the
custom glyph against a browser image. The CLI 276 Gallery scenario passed all 464 steps on the default configuration.

### Inline drawer gate

Run node drawers.cjs from tools/reference for a 1040 by 640 CSS pixel
viewport in light and dark at 1x and 2x with reduced motion. Require five
stable captures per state. Check each named control, heading and navigation
region within one CSS pixel on each edge. Compare each measured browser
box independently, including the panel and its sections, plus the entire
viewport. At most 1% of pixels per crop may have any RGB channel difference
above 8. Check five pointer actions by browser coordinates with exact
focus and body content. Include start, end, bottom, large, full without
header and footer, and RTL. Do not force a fixed width when flex sizing
shrinks the panel. This gate covers settled inline layout only.

For the separate motion gate, seek Fluent's small start drawer at 0, 50,
125, 200 and 250 ms during mount, exit and re-entry. Use 0 and 1 ms for
reduced motion. Compare the post-finish layout at the last sample.
Require the full viewport and the visible portion of the translated
panel to pass the same 1% limit at tolerance 8. Also check an interior
flat fill pixel within one channel unit when at least 8 logical pixels
are visible. Preserve all failures. Drive exit and reopening with the
same physical pointer coordinates in both hosts.

Run node drawer_motion.cjs in tools/reference. Replay with
`python -B tools/drawers.py <cli> <ruvis-crate> <settled-directory>` and
`python -B tools/drawer_motion.py <cli> <ruvis-crate> <motion-directory>`.
The settled run also checks the example and the state lifetime fixture.
Generated variants stay in the example's ignored target directory.

The first browser run HCYu1X and repeat voldxJ agreed on all 44 PNGs.
ECQp5d keeps those frames and adds an explicit same-coordinate pointer
move after reopening. Chrome hit-tested Reset before this move without
applying hover until the move. CLI 276 incorrectly moved focus from Close
to Open on unmount. CLI 278 removed that transfer. CLI 280 handles viewport
units in the keyframes but with Ruvis 6991b0e the reopened button still
highlighted early, failing 16 overlapping regions and eight motion endpoints.

CLI 281 with Ruvis 224bfcb passed ECQp5d, 48 frames and 516 steps, plus
18 example and 22 lifecycle steps. The 264 named boxes had zero edge error.
9juajY passed 216 steps and 84 motion frames. Three independent native runs
agreed byte for byte. Flat samples differed by at most one channel unit.
This is not pixel identity with Chrome. The largest individual difference
was 233 at light 2x exit 50 ms. Per-control animation crops, header and
footer scroll separators, and overlay behavior remain outside this gate.
The Gallery default configuration passed 481 steps with CLI 280, including
the Cards to Report details flow. The full Gallery matrix has not been
repeated for this change.

## Overlay drawers

OverlayDrawer and the default Drawer use five identical Chrome captures per state. Each viewport, surface, header, heading, body, footer and button allows at most 1% of pixels above 8 RGB channel error. Inspected edges allow 1 CSS px. Focus, role, modal state and heading association must match exactly.

Run `node overlay_drawers.cjs` and `node overlay_drawers.cjs --reverse` from
`tools/reference`. From the workspace root, replay the output with
`python -B tools/overlay_drawers.py <cli> <ruvis-crate> <recording-directory>`.
Append `--reverse` for the second recording. Use a host with
`modal-restore-focus=1` and support for `restore-focus="false"`.

Chrome 159 and Fluent 9.75.0 recording `lHZL7n` covers 27 states per theme and
scale at 1040 by 640. CLI 284 and Ruvis 21b1e30 passed 948 steps with zero
edge error in 384 inspected boxes. The 660 original visual regions passed.
A separate check on those 108 captures included the 4px margin on all 272
buttons and found no pixels over 8. The default Drawer additionally passed
20 controlled steps, including repeated rejection and request ordering.
Its inline branch passed the 18-step inline example.

### Grouped drawer verification

The settled drawer scripts group both themes and scales by entry. Each
entry uses one native test matrix. The inline example shares its host
with the default settled checks and keeps its own motion setting.
The overlay script also supports the separate `--reverse` recording.

Append `--recheck <capture>` to either original command to verify the
saved matrix offline. For older per-profile runs, append
`--legacy <folder>` and supply the original CLI path or the SHA-256
recorded in the old report. Keep the original generated variants in the
example's ignored target directory. The checks require the matching
scenario, fixture, trace, report and PNG inventory. The historical CLI
digest alone cannot establish the identity of the old host binary.

Each run writes to a fresh directory. The inline drawer also records
the visible 4 CSS pixel button margins and heading weight, size and
line height in `additional.json`. These checks can fail the run while
preserving the historical `report.json` comparison. Exit codes are 0
for pass, 1 for a threshold failure and 2 for invalid inputs or failed
execution.

### Controlled drawer dismissal

Run `node controlled-drawer.cjs` from `tools/reference` with the pinned
Fluent packages installed. From the workspace root run
`python -B tools/controlled_drawer.py CLI RUVIS RECORDING`. Use a renderer
that preserves empty focus on a rejected backdrop dismissal. Run
`examples/drawers/controlled.json` separately for the original label
activation sequence. This comparison uses the same actions with pointer
movement, press and release at each button's center.

Compare 11 settled states for each theme and scale with reduced motion.
Check two rejected Escape requests, then press the backdrop. Focus leaves
Close on press. The drawer stays open and emits a single backdrop request
on release. Allow enables dismissal on the next Escape. Verify empty focus,
Tab to After, and the full request history on reopening. The separate
forward and reverse OverlayDrawer recordings cover accepted backdrop clicks.

Check the dialog name, modal state, heading association, heading level and
typography. Require all header, body, footer, control and panel edges to
match within 1 CSS pixel. Check the viewport, each original part and each
part with 4 CSS pixels of clipped margin independently. Keep the 1% limit
above 8 RGB levels and the one-level limit on sampled fills and edges.

Keep the reverse run separate. In `ACzp9W` the React portal moves to After
on Shift+Tab following Escape, Close or an outside click. The HTML source
order puts Open before the dialog. The native run fails the first After
assertion at step 77. These are settled reduced-motion comparisons and do
not establish intermediate-frame parity.

The inline drawer retains the final transform with CSS `forwards`. Chrome
reported a finished forwards translation on reopen. CLI 286 and Ruvis
cb877eb passed ECQp5d (4 × 129 steps plus 18 application and 22 lifecycle
steps) and 9juajY (216 steps across eight motion configurations). The earlier
21b1e30 run failed settled step 44 with a retained exit transform. The
separate 493-step Gallery run used CLI 284, 21b1e30 and the prior inline
animation fill, with the new modal preview.

## Message bars

Retain the [MessageBar license](../crates/rufluent/licenses/react-message-bar.txt)
including the preview name in the original distribution.

Use the same 1 CSS px edge, 1-level flat color and 1% above 8 gates for
the full viewport, each bar, symbol, title, body, actions and button.
Check each button again with its 4px focus margin. Verify title associations
and exact focus for each keyboard step. Require five identical samples per
state before comparing. Announcements and automatic reflow need separate
tests.

Run `node messages.cjs` in `tools/reference`, then repeat with
`--resize`, `--update` and `--rtl` separately. For each printed capture
directory run `python -B tools/messages.py CLI RU VISUAL_DIRECTORY` from the
workspace with the matching flag. CLI is the Ruvue executable and RU is
the Ruvis crate directory. Prepare rufluent and rufluent-messages first.

| React 9.75.0 capture | Steps across four configurations | Inspected boxes | Result |
| --- | ---: | ---: | --- |
| gdvGo4 keyboard and dismissal | 396 | 240 | Pass |
| ewihE6 widths 640, 260, 245, 310, 640 | 260 | 160 | Pass |
| ZUyg5K live title update | 92 | 32 | Pass |
| XF11Ml right-to-left | 396 | 240 | Pass |

All four passed on CLI 291b with source291 and Ruvis 1429bb8. The first
three also passed on CLI 289 with its matching source and Ruvis 379e593.
The resize run originally exceeded 272 checks with separate flex children.
The title now shares the paragraph with the body. The right-to-left run
went from 456 differences to 136 with explicit paragraph direction, then
zero with alignment based on the sum of rounded run widths. All measured edges matched.

A separate instrumented run recorded five announcement requests on mount
and one on remount. Resizing did not repeat them. Information uses polite
delivery and the other intents use assertive delivery. The native scene
retains only the last request, so simultaneous messages can be lost.
Actual screen reader speech and group exit motion remain unverified.

## FluentProvider gate

Retain the [provider license](../crates/rufluent/licenses/react-provider.txt).

Before native capture, require five identical Chrome samples per state, exact button roles, names, disabled states and focus, and button edges within 1 CSS px. Compare the viewport, each row, label, swatch and button, and each button expanded by 4 CSS px independently. At most 1% of pixels in any region may differ by more than 8 per RGB channel. Sample row background, swatch and button fill at (6, 6) from the upper left with a channel tolerance of 1. Test light and dark at 1x and 2x. Switch the nested theme twice and require the final active row to match its original RGB bytes.

From `tools/reference`, run `node themes.cjs --check` and `node providers.cjs`.
Prepare `rufluent` and `rufluent-themes`, then run
`python -B tools/providers.py CLI RU VISUAL_DIRECTORY` from the workspace
using the printed directory. Capture PYJmA9 with CLI 291b, source291 and
Ruvis 1429bb8 passed 636 steps, 560 button boxes and 1,720 image regions.
Maximum button edge error was zero. The provider declarations are generated
from React 9.75.0. Keep the [tokens](../crates/rufluent/licenses/tokens.txt)
and [theme](../crates/rufluent/licenses/react-theme.txt) licenses with them.

The same kit without a provider passed button capture yNTzoa (4 x 145)
and toggle capture Bb2PcD (4 x 992), with zero measured edge error.

## Static table gate

Retain the [table license](../crates/rufluent/licenses/react-table.txt).

Before native rendering, record React 9.75.0 with `node tables.cjs` in
`tools/reference`. Require five identical samples per state, no focused
element, exact table names and source-order row, header and cell semantics.
At rest compare table, row, column header and cell edges within 1 CSS px.
Check all three table bounds in every state. Compare the viewport, each
table, row group, row and cell separately with at most 1% above 8 per RGB
channel. Require row background samples 3 CSS px from the left at mid-height
within one channel level. Resizing back must restore the original RGB bytes.
Keep the browser AX row groups in the evidence. Native row group roles,
spans, automatic widths and sorting require separate verification.

Prepare `rufluent` and `rufluent-tables`, then run
`python -B tools/tables.py CLI RU VISUAL_DIRECTORY`. The aNmS7G capture
passed on CLI 297 with source297 and Ruvis a7aa63a. Four configurations
ran 41 steps each. The 228 measured boxes had zero edge error and 1,104
regions passed. The initial two header sizes inherited a 20px line height.
Using the measured `normal` on the header's inner flex container resolved
the text raster differences. CLI 296 exposed correct role names but still
reported the elements as divs. CLI 297 preserved the six source tag names.

The three tables were 123, 103 and 80 CSS px high at 608px width.
At 300px width the small table grew to 109px as Research notes wrapped.
The test verifies restoration after widening, row hover, text and focus.
The companion five-step scenario also checks that Tab leaves the static
table unfocused.

CLI 299 with the adjacent Ruvue checkout and Ruvis a7aa63a reproduced
the table measurements and all 24 native PNG files byte for byte.

## Gallery matrix

Run `python -B tools/gallery.py CLI RU --matrix`. The matrix shares a
compilation across four fresh native host processes. Omit the flag for
separate compilations. The gallery includes a notification panel, a
switchable local theme and a static table under Cards / Report details /
View notifications. The upload assertion checks the complete inline text,
including the nonbreaking space, and the group name separately. The former
body-only assertion failed at step 544 in all four configurations after
the text was combined into a single paragraph.

The source-matched CLI 297 and Ruvis a7aa63a run passed 551 steps per
configuration with 32 screenshots each. The runner adds inspections, waits and captures
to the 511-step application scenario. These are
native integration checks. The independent React comparisons above supply
the visual thresholds. The adjacent CLI 299 also prepared the Gallery and
passed strict Clippy.

## Sortable table gate

Generate the reference with `node tables.cjs --sort`. Keep five identical
browser samples per state and check both light and dark at 1x and 2x.
Require exact column header names and sort states, button names, row order
and focus after Tab, Shift+Tab, Enter, Space, hover and pointer activation.
The static column must omit aria-sort and stay outside the tab sequence.
Measure cell, button and table edges within 1 CSS px. Compare each table
region, header including 4px of focus margin, arrow, and entire viewport
separately. At most 1% of pixels in each region may exceed 8 per channel.
Row and header background samples must stay within one channel level.

Run `node table_assets.cjs` in `tools/reference` to check the two SVG
paths against the pinned icon package. Prepare the kit and table example
and run `python -B tools/tables.py CLI RU VISUAL_DIRECTORY --sort`.
QrC0lk covers 14 states in each of four configurations. CLI 301 with
source301 and Ruvis ee6323d passed the action checks but exceeded 30
visual limits. The hovered header background covered the collapsed row
separator in three frames per configuration. Ruvis d96d7b1 preserves
the opaque rule over that background. The rerun passed all 916 steps,
724 box checks and 1,224 visual regions with zero measured edge error.
CLI 302 with source302 reproduced all 56 native screenshots byte for
byte. The static aNmS7G suite also passed after the change.

The main workspaces with CLI 304 and Ruvis d96d7b1 reproduced all 80
static and sorting PNGs and case metrics from CLI 301 with the same
renderer. The Gallery replay used CLI 302 with source302 and identical
Rufluent component and Gallery sources. Each of the four profiles passed
524 scenario actions and 564 steps including inspections and captures.
The Recent files checks verify ascending, descending and ascending again
after Enter and Space, including the relative vertical order of Draft
and Research notes. The 128 Gallery screenshots document integration.
The independent table fixtures provide the React pixel comparisons.

## Table cell layout gate

Use `node tables.cjs --layout` in tools/reference and replay with
`python -B tools/tables.py CLI RU REFERENCE --layout`. Use the static
table gate for three densities, pointer changes and 640 to 332 to 640
resizing. Require five stable Chrome images per state. Compare the
viewport, table structure, layout, media, main and description regions
individually. At most 1% of pixels per region may differ by more than
8 in any RGB channel. Require flat samples within 1, box edges within
1 CSS px, exact return images and exact accessible cell names even
when the main text is truncated. Keep all failures.

Use `--avatars` on both commands for the density inheritance check.
Apply the same limits to each additional avatar region. Require
32, 24 and 20 CSS px for inherited sizes and a 16px explicit override
in each density. Preserve each accessible image name and cell name.

CLI 304 and Ruvis 41348f1 passed MWz801 and pBRlsr with 164 steps
each. Their 480 measured boxes had zero edge error and all 5,088
regions passed. Earlier x5sieJ revealed that a vertical flex cell
could compress 36px of content to 24px. The block formatting change
in 44228ce corrected the height with the original flex declaration.
MWz801 exposed 52 more failures at the edges of the 16px SVG media.
The compound path coverage fix cleared them. The same renderer also
passed the static and sorting fixtures, 1,080 steps combined.

## Table cell action gate

Use `node tables.cjs --actions` and `python -B tools/tables.py CLI RU
REFERENCE --actions`. Keep five identical Chrome samples for each of
16 states per profile. Check the full keyboard and pointer activation
history, focus, names and roles. Require at most 1 CSS px of edge
error, row background channel error at most 1 and at most 1% of pixels
above 8 per channel separately in each viewport, structural box,
action container, button and 4px focus expansion. Include pointer focus
while the pointer leaves the row, reverse Tab and a persistent action.

For iwhIHI the action wrapper uses a half-height translation. Compare
Chrome client rectangles to the button's painted bounds and require the
offset from layout to be exactly half its height. The original mixed
comparison reported 128 spurious 12px differences. With that correction,
CLI 311 and Ruvis 41348f1 still exceeded 340 pixel limits. Ruvis
8db1821 retained native glyph rendering for eligible device-aligned
translations. All 908 steps, 628 boxes and 1,408 regions passed. The
three independent runs produced identical metrics and 64 identical
native images. These checks cover single buttons in left-to-right rows.

CLI 315 and Ruvis 6f5352f on the local main workspaces passed all five
table suites, with 2,316 steps, 2,060 measured boxes at zero edge error
and 8,824 visual regions. All 192 native images matched their earlier
accepted native runs byte for byte. The Gallery replay with CLI 311,
source311 and 8db1821 used the same Rufluent source and scenarios.
Each configuration passed 532 actions and 572 steps including captures
and inspections. Tab reached both Choose buttons after the File header.
Enter selected Draft and Space selected Research notes.

## Table selection gate

Run `node table_selection.cjs` in tools/reference. Use all 17 states in
both themes at 1x and 2x with five stable samples per state. Require the
two table names, input roles and names, checked and mixed states, focus
and activation history to match Chrome. Check initial structural boxes
and each state's inputs and tables within 1 CSS px. The first column
must stay 44px across the resize. Test the viewport, table, groups,
rows, cells and each indicator separately. At most 1% of pixels per
region may exceed 8 RGB levels in any channel. Require a byte-identical
RGB return to the pre-resize frame for each implementation.

Capture a second series with `--appearances` for brand and neutral
selection backgrounds. Use the same states and limits. In both runs
sample the flat background of each row away from the selection column
and allow at most one channel level of difference.

The first CLI 315 and ff17d67 runs retained both failures. yunevT
reported 36 regions above the limit, all on the mixed checkbox at 1x.
ywW4L4 reported 472, including row backgrounds painting under a
transparent collapsed rule. Each replay passed the 852 actions and
inspections and had zero error in the 580 measured boxes.

Replay with `python -B tools/table_selection.py CLI RUVIS REFERENCE`,
where CLI is the Ruvue executable, RUVIS is the Ruvis crate directory
and REFERENCE is the browser output directory. Append `--appearances`
to both capture and replay for the second series.

Ruvis 706cbe9 fixed SVG coverage where the mixed indicator combines
straight segments and curves. All 36 failures cleared. Raising the
indicator's stacking order alone did not fix the second series. The
next row obscured the header checkbox's keyboard outline. In 8185e4a,
the renderer preserves the outline and distinguishes positioned cells
from static cells at a transparent collapsed border. All 472 failures
cleared with the original limits and no extra component z-index.

Gallery ran on CLI 317 with its matching source and Ruvis 706cbe9.
The four profiles each passed 544 scenario steps plus 40 additional
checks and captures, producing 128 images in total. The Mark all files
checkbox reported checked, mixed and unchecked as the user toggled
the header and then each file. Enter and Space activated the two row
actions. The 135 files compared across component sources, Gallery,
table examples, the library manifest and the Gallery test matched
the main workspace. The separate appearance fixture exercises the
later rendering fixes.

CLI 318 and Ruvis 8185e4a passed the seven table suites on main.
The browser references were aNmS7G (static), QrC0lk (sorting),
MWz801 (layout), pBRlsr (avatars), iwhIHI (actions), yunevT
(selection) and ywW4L4 (appearances). Across all four profiles
the runs passed 4,020 steps and 14,400 region checks. The maximum
edge error across 3,220 boxes was zero. All 328 native PNGs matched
their previous passing native runs byte for byte. Browser comparisons
use the regional limits above. Gallery preparation and strict Clippy
also passed on this pair.

## Toolbar acceptance criteria

Capture Fluent UI React 9.75.0 using tools/reference/toolbars.cjs in
light and dark themes at 1x and 2x. Require five identical samples per
state. Compare toolbar, group, divider and button border boxes to within
1 CSS px per edge. Compare every frame and every toolbar and button
region (including 3 CSS px for outlines). At most 1% of pixels in
each region may differ by more than 8 in any RGB channel. Require
matching names, roles, orientation, disabled states, keyboard focus
and activation history. Include both axes, wrapping, disabled buttons,
Home/End, Tab exit and reverse entry, Enter, Space and pointer input.

Toolbar choices add controlled rejection and local state. Keep the
toolbar limits and sampling rules above. Check every toggle's pressed
state, every radio's checked state, the focused element and ordered
change proposals after each action. Include repeated activation of
the selected radio and a rejected toggle proposal.

Run `node toolbars.cjs` in tools/reference and then
`python -B tools/toolbars.py CLI RUVIS REFERENCE` at the root.
Pass `--choices` to both commands for the selection fixture.

CLI 847 and Ruvis 2298281 replayed the two toolbar fixtures across
light and dark themes at 1x and 2x. The 1,080 steps cover 168 images.
In addition to the existing viewport and control checks, the runner
checks every toolbar box, including presentation separators, with a
4 CSS pixel margin clipped to the viewport. All 2,472 added regions
had zero pixels above the eight-level RGB tolerance. The report records
non-identical pixel counts and region areas separately. The diff folder
contains the maximum absolute channel difference for each pixel.

The earlier oPwhLH capture used a 317px provider in a 360px viewport.
All 48 dark frames exceeded the viewport gate because the remaining
43px showed the white document body. UJ6whm uses the same 360px
border box as App.rv. The two captures agree on all dimensions,
focus and actions. All light images are unchanged. The only changed
pixels in the dark references lie below the original provider.

CLI 323 with source323 and Ruvis 62c5314 passed 4 x 93 steps, 76
initial box checks with zero edge error, and 2,976 visual regions.
The earlier keyboard failure at step 53 was a lost return position.
With the last command retained on exit, Shift+Tab returns to Send,
Reset and Undo. The final click on Copy completes History PUMC.

On CLI 327 with source327 and Ruvis a8d8505, 61uL5j passed 4 x
177 steps. All 36 initial boxes matched and all 1,224 regions met
the original thresholds. The three independent runs produced identical
72-frame native images. The maximum channel difference inside either
toolbar was 1. The history text below the controls still differs.
For example, in dark 1x frame 13 the semicolon at (208,128) differed
by 131. The viewport had at most 27 pixels above 8 at 1x and 120
at 2x. Retain this difference when assessing text layout.

The command tests cover stable sets of buttons. Removing or disabling
a remembered command, nesting toolbars, and icon stacking still need
dedicated browser comparisons.

The main workspace replay used CLI 330 (27c9a5c4b047) and Ruvis
a8d8505. After preparing both packages, UJ6whm and 61uL5j passed
1,080 steps across four profiles with 112 initial box checks and
4,200 region checks. The case reports and 168 native PNGs matched
the CLI 327 runs on the same component sources. The library and
the standalone consumer passed strict Clippy. The earlier missing
factory error came from using an old prepared library with a new
consumer. Regenerate both packages after changing the exports or
the Rust logic of their components.

Gallery used the same 134 component, application, manifest and scenario
files as main in an isolated CLI 327 workspace with Ruvis a8d8505.
All four profiles passed 555 scenario steps plus 40 checks and captures
per profile, retaining 128 images. The File commands toolbar was
horizontal. Mark all files reported true, mixed, false, true, false.
The final two changes came from Enter on Select files and Space on
Clear marks. End focused Return to projects. CLI 330 separately
prepared the main Gallery and passed strict Clippy for it.

## Tags

Capture the 9.75.0 tags on Chrome in light and dark modes at 1x and
2x. Require five identical samples for each state. Before replay,
require matching button names, disabled and pressed states, group
semantics, focus and ordered selection and dismissal requests.
Check group, tag, and button geometry within 1 CSS px per edge.
For each frame, the viewport, every group, each tag and each button
(including a 3 CSS px outline allowance) may each have at most 1%
of pixels above an 8-level difference in any RGB channel. Preserve
differences and the original thresholds. Include all sizes, filled,
outline and brand, both shapes, secondary text, disabled tags,
Tab and arrow navigation, Delete, Backspace, Enter, Space and pointer.

The compact interaction check uses the same gates. Measure the buttons and
SVGs in two additional horizontal groups, small and extra-small. Compare
each border box and its surrounding 3 CSS px, as well as the viewport,
at rest. Require both secondary names to include the primary name.

After installing the pinned reference dependencies, run
`node tag_assets.cjs`, `node tags.cjs` and `node tags.cjs --compact`
from `tools/reference`. Run `python -B tools/tags.py CLI RENDERER REFERENCE`
from the workspace root with the first capture directory. For the second
directory add `--compact`. Use the same CLI and renderer to prepare
`rufluent` and `rufluent-tags` before each build. Each capture records
five identical hashes per image. The SVG path comes from DismissRegular
in react-icons 2.0.344 under the bundled MIT license.

The first capture SuOZlL used an unsupported appearance and was discarded.
The replacement wz5SCK uses brand. The native replay keeps all tags mounted
to compare the exact sequence of dismissal and selection requests.
A separate 18-step native removal test checks inherited disabled state,
pressed false to true, removal and focus transfer. The last removal
clears focus before Tab reaches Done. This test has no screenshot baseline.

An absent aria-pressed originally became false. The optional getter then
failed scalar projection. CLI 337 preserves absent, false and true.
With Ruvis afd29a6, matching July's circular shape and the filled
secondary button's horizontal borders reduced failed regions from 728
to 217. The 1,688 geometry checks and 1,924 main scenario steps passed.
The first rendering candidate still failed 11 dark 2x crops of Finn's
unselected removal button. Each contained 41 pixels over 8 in 64 by 64.
The cutoff remains 1 percent.

For controlled selection, require the same geometry, region and repeated
capture thresholds. Compare every focused name, every pressed state and
the ordered request log after each key, including two consecutive
rejections, circular navigation and reverse re-entry.

Use `node tags.cjs --controlled` and pass its directory with
`--controlled` to the Python replay. Chrome logged BACCD in all four
profiles. Apple toggled off after Berry toggled on. Cherry stayed pressed
after Space and Enter, Date stayed unpressed, and Shift+Tab then Tab
restored Apple then Date.

CLI 337 and Ruvis 4f23bdc passed all four profiles. Uniform stroke
handling for equal colored edges fixed the 11 remaining crops.
The standard replay (wz5SCK) passed 4 x 481 steps plus 4 x 18 removal
steps, 1,688 boxes and 4,664 regions. The compact replay (FnA8SN)
passed 4 x 7 steps, 56 boxes and 68 regions. Its 24px wide secondary
buttons contained 16px and 12px icons respectively. The controlled
replay (gH1cqq) passed 4 x 127 steps, 352 boxes and 1,092 regions.
All three reported zero maximum edge error. Local reports under
`target/rust/tagsized/target/rust` are tags-sqvsvt0_, tags-8rw2vikm
and tags-03ds5rxe respectively. The 88 standard native PNGs matched
the independent Ruvis run byte for byte. These checks cover horizontal
toolbar groups. Listbox roles, editing, drag reordering and real
screen-reader output were not evaluated.

Final reruns from the main workspace using CLI 337 and Ruvis 4f23bdc
matched all three isolated reports and all 144 native screenshots byte
for byte. Reports are under `target/rust/tags-q0135o9i` (standard),
`tags-rk6cdgvr` (compact) and `tags-t3vnp90p` (controlled).

## SearchBox

Use Fluent UI React 9.75.0 and Chromium with reduced motion at light
and dark 1x and 2x. Capture five identical frames per state. Check every
root, search input and visible icon within 1 CSS px per edge. At most
1% of each root expanded by 4 CSS px and of the full viewport may differ
by over 8 in any RGB channel. Require exact focus, value, disabled and
read-only states, searchbox role and clear action name. Record DOM
input, search and change separately from React callbacks. Exercise
Enter, Escape with and without text, click clear and Tab across disabled
and read-only controls. Keep failed captures and native comparisons.

The Gallery replay gallery-kzv3gplj used CLI 337 and afd29a6 before the
compact interaction CSS was added. Each profile passed 565 scenario
steps and 40 additional checks and captures, retaining 128 images across
four profiles. In review changed from unpressed to pressed. Delete on
In review Remove removed the pair and put focus on Internal, a regular
button with no pressed state. This verifies the medium Gallery instance.

The SearchBox baseline is generated by `node search.cjs` from
`tools/reference`. Two runs fF8XcG and wUL5g2 produced identical
56 PNGs and four JSON traces. Escape on a nonempty editable field
produced DOM input, React change and DOM search. A second Escape on
the empty field produced none. Clicking clear after typing b committed
the edit then notified React with a click and the empty value.

An isolated prototype in target/rust/search345 (CLI 345 and Ruvis
b992b53) replayed 111 steps at light 1x. Field values, focus, disabled
and read-only states and input rectangles matched across 14 states.
People still had 288 pixels over 8 when Notes was focused at steps
10 and 11 of the zero-based capture sequence. That prototype covered one profile and did not yet verify icon
geometry or native event order.

The subsequent four-profile search-dscmb8ua replay on CLI 346 and
b992b53 retained those two light 1x failures and two dark 1x failures
of 280 pixels each. Ruvis 44468c7 corrected text composition on rounded
surfaces with transparent borders near a caret. The original thresholds
were retained. CLI 348 and 44468c7 passed the official search-erj7i2c8
replay. Its report and all 56 PNG files matched the independent Ruvis run
search-dj4uybp3. The four profiles each passed 125 visual and semantic
steps and 27 event steps. All 1,060 measured boxes matched exactly and
392 viewport and field regions passed. Root and visible icon geometry
come from snapshots taken at each state. The clear name and disabled
state are checked on the focused field. Chromium exposes even the
collapsed clear actions in AX, while the host snapshot omits their
zero-sized boxes. No platform screen-reader result is inferred.

Run `node search_assets.cjs` and `node search.cjs` in tools/reference.
Prepare rufluent and rufluent-search and run
`python -B tools/search.py CLI RENDERER REFERENCE` from the workspace root.
The events check compares DOM event types and values in order after each
action. React callbacks are checked separately in the reference and
the Rust model is checked through the editor value and Gallery output.

The integrated Gallery run gallery-ejabzkd3 on CLI 348 and Ruvis
44468c7 passed 620 steps per profile, including search, no match,
Escape, clear and focus checks. Each profile captured 33 distinct
views. The Gallery and the standalone consumer passed strict Clippy.

## InfoButton and InfoLabel

Capture React 9.75.0 at light and dark 1x and 2x with reduced motion.
Require five identical images per state, exact button names, expanded
state, keyboard focus, note visibility and activation order. Measure
labels, visible icons, buttons and open surfaces to within 1 CSS px
per edge. Limit pixels differing by more than 8 in any RGB channel to
1% of the viewport and of each component box expanded by 3 CSS px.
Check the arrow separately in its visual box with the same threshold.
Exercise all three sizes, hover, press, Escape, Tab and Shift+Tab,
pointer dismissal, a standalone trigger and a label without info.

The React reference from `node info.cjs` in tools/reference produced
identical 64 PNGs and four JSON traces on runs EuREKy and OTlhS6.
Compare accessible buttons by unique name because CDP can serialize
descendants after later siblings. Verify actual focus after each input,
including returning from Team to Name with Shift+Tab. Escape emits a
close notification. Tabbing from the note to another control closes it
without that notification. The event probe checks these transitions
and counts the Continue action independently.

The first native test lost the outside click at step 52. Removing the
note during focusout cleared the other button's pointer capture before
release. The isolated Ruvis 1aeef4f fix preserved that capture. With
CLI 351c and explicit programmatic focus, the four 63-step scenarios
and four 47-step event traces passed. After matching by unique name,
35 visual failures remained in info-rxnfkl9j, including arrow edges
and half-pixel offsets at 2x. The original positional comparison is
retained alongside the corrected analysis.

For the controlled and initially open standalone button, require
exact expanded state, note presence, focused role and name, and the
complete open-change history after each key or click. Include ignored
requests, accepted requests, closing by Tab and Escape and a disabled
trigger. Run each sequence independently at light and dark 1x and 2x.
This additional gate checks behavior only.

Explicit HTML autofocus in the note produced the same 64 images
as programmatic focus. Truncating the local CSS arrow length to the
browser's 1/64 px layout unit before positioning cut 35 failures to
18. Painting the two-tone keyboard ring above the arrow reduced this
to 12 with CLI 354 and Ruvis 1aeef4f (info-ohh3xm0b). This run and
the isolated info-h40lmao7 matched in all 64 images and case records.

Ruvis candidate c7f7c0a preserves the logical rotation origin when
snapping the local drawing rectangle. The isolated replay info-o5mf5j8k
passed all four profiles at 63 visual and 47 event steps each. The
1,108 measured boxes were within 1 CSS px. All 1,192 regions passed
the original gate. Both independent libraries reproduced all 64 native
images byte for byte. The two renderers can still differ within budget.

For a fresh reference, run `node info_assets.cjs` and `node info.cjs`
in tools/reference. Prepare rufluent and rufluent-info, then run
`python -B tools/info.py CLI RENDERER REFERENCE` in the workspace.
The icon check uses the six Info regular and filled SVGs at 12, 16
and 20 from @fluentui/react-icons 2.0.344, under the bundled MIT license.

The isolated info358 consumer used CLI 352, Ruvis c7f7c0a and the
shared popover styles. All 64 native captures and case metrics matched
info-o5mf5j8k. The separate TldXLQ React probe from
`node info_control.cjs` verified two rejected requests, acceptance,
and an open controlled note retaining its state when Tab moved focus
to Allow. A subsequent click requested close before activating Allow.
Escape from the initially open note returned to no focused control.
Each of the four profiles passed 49 controlled and 25 initial steps
in info-control-h5okrzd2.

The separate Popover arrow replay against bvs9D6 reduced 28 failures to
three in popover-arrows-cvztxtc3. At 1x the light Status and Options
arrows had 10 and 8 pixels above threshold. Dark Options had 8. Both
2x profiles passed. This remains an open difference.

With CLI 354 and Ruvis c7f7c0a on the local main paths, info-7yqaerqy
passed 4 × (63 + 47) steps. Its 64 native PNGs and case metrics matched
the isolated run. Recreate the 4 × (49 + 25) control checks from
info-control-mq1rqnll with `node info_control.cjs` in tools/reference and
`python -B tools/info_control.py CLI RENDERER REFERENCE` from the root.
The same build passed popovers-h7wt225_ without arrows (4 × 135).
With arrows, popover-arrows-3_vd2xt_ reproduced the three residual
failures and all 52 native images from the isolated run. Keep this
separate from the passing InfoButton comparison.

The controlled InfoButton Gallery run gallery-ugkpvnue passed 628 steps per
profile with CLI354 and Ruvis c7f7c0a. Of 136 screenshots, 132 match
gallery-h9xu47w6 byte for byte. Only the four info captures changed.
Strict Clippy passed for the library, Gallery, info and popovers consumers.

## AvatarGroup and AvatarGroupItem

For static spread and stack rows use the pinned React 9.75.0 release
in light and dark at 1x and 2x. Require five identical frames per
state. Check each named group's role and accessible name, the order
and names of images, and Tab traversal past the groups. Compare group,
item and avatar edges within 1 CSS px. Each group and each avatar crop,
including a 3 CSS px margin, and the viewport may have at most 1%
of pixels above a difference of 8 in any RGB channel. Check explicit
small and large sizes, default size 32, RTL and size changes in place.
Pie and overflow require separate measurements.

For the direction comparison `node avatar_groups.cjs` uses FluentProvider
direction and an explicit flex container. `--direction` switches the
provider from RTL to LTR and back on the same two resize interactions.
`--local-dir` sets only the HTML group's direction inside an LTR provider.
The local variant reverses layout while keeping initials and physical
left margins in the provider's convention. The RTL provider reverses
initials and places spacing on the right.

The first local-only replay avatar-groups-09r7iv89 had 96 region
failures, all in the RTL row. Distinguishing provider direction from
local HTML direction reduced that to one in avatar-groups-0gecpvt9.
In dark 1x frame 2, the Alan Turing crop retained 28 pixels above 8.
In both ykvHQ1 and sgLFV3, Chrome changed 36 pixels above 8 around
the same circle between frames 1 and 2 and restored them in frame 3,
with the row geometry and text unchanged. Keep this difference open.

The initial nested React provider Hcj9cA created a line box around
an inline-flex group. This shifted the following button and the bottom
of the dark surface by 5 CSS px. The explicit flex version hvUHEG
matched all 4 × 23 steps in the isolated layout probe
avatar-groups-4xluvran. Removing the redundant group direction under
the provider in uTCFDd reproduced the same 24 Chrome PNGs. Restoration
compares decoded pixels, as two encodings of an identical frame can
have different PNG byte streams. Five consecutive samples within
each state must still be byte-identical.

CLI360 with source360 and Ruvis c7f7c0a passed the provider and dynamic
fixtures in groups361 (uTCFDd and oupy0P), each with four profiles of 23
steps, zero edge error and no failing regions. The local HTML direction
fixture ykvHQ1 reproduced the same single dark 1x failure in
avatar-groups-fihurv63. Run `python -B tools/avatar_groups.py CLI RENDERER REFERENCE`
with the corresponding capture directory, adding `--direction` for dynamic
direction or `--local-dir` for the local HTML case.

CLI361 with Ruvis c7f7c0a passed dynamic avatar-groups-uzfp2smh and
static avatar-groups-qa_tn5nb (4 × 23 steps per fixture, zero edge
error). Local avatar-groups-p3bzswbt still failed only the Alan Turing
crop in dark 1x frame 2. The library tests and strict Clippy passed for
the library and avatar-groups consumer. Run `node avatar_partition.cjs`
from tools/reference and the Rust partition test to check the same 21
cases, including limits zero and one and pie partitioning. The Gallery
prepare failed on span.required at 36 × 240 inherited combinations.
Keep the compiler limit of 8192.

## AvatarGroupPopover

Before measuring, lock the stack fixture to seven people, four slots,
and React 9.75.0. Use light/dark at 1x/2x, reduced motion, five stable
samples per state. Require the same focused role and name, dialog and
list presence, member order, trigger expansion and external action count.
Allow at most one logical pixel per edge on group, trigger, surface,
list, member and avatar boxes. Allow at most 1% of pixels with maximum
RGB channel difference above 8 in each of those crops and the viewport.
Keep failures for keyboard traversal, dismissal or rendering separately.

The initial aSCGPS hit at (55, 135) landed on a member inside the open
layer. The extended fixture clicks Before outside the layer before clicking
After. Capture o99iyZ failed stability in dark 2x frame 3. The third of five
samples differed within physical [35,425,84,461), with channel peaks 3/2/12.
After waiting another 500 ms before the first sample, a1MYwx passed the
same five-sample rule in all 52 states. The reference opens a 238 × 146
dialog at (5,104) including its border and padding. Both Tab directions stay
on Overflow, Escape and blank-space dismissal restore the trigger, and
clicking Before dismisses the layer while preserving focus on Before.

The existing theme fixture PYJmA9 passed all 4 × 159 steps on the
updated provider in themes-g65mcwre. All 560 boxes had zero edge error.

In overflow364 the raw pointer sequence used separate move, press and
release actions. CLI364b with Ruvis d648fc7 passed focus, member order
and geometry across 4 × 61 steps. There were 348 failing visual regions.
The trigger lacked the explicit Segoe UI font and the tooltip, and the
default host outline differed from Chromium. The tooltip's root also
matched the wrapper's scoped anchor selector in overflow365, shifting
the stack trigger 4 px left. In overflow366 the wrapper has its own class
and the scrolling list is separate from the focus outline.

The isolated fixture with the tooltip and separate scrolling list
(overflow366) removed the layout shift. Suppressing a delayed hint after
pointer dismissal in overflow367 left 100 visual issues. Focusing the
surface with either input method reduced that to 24 in overflow368.
With the original structure, this was six open frames per profile.
The same 24 failures reproduced with the group item inside each list item
in overflow370. In overflow371, the experimental renderer 5a48b65
cleared all 24 on a1MYwx but introduced 12 regressions each on oupy0P
and uTCFDd, all at 56 px. It is not an accepted renderer baseline.

For the overflow trigger size sweep keep the same one-pixel edge and
1% per-crop RGB thresholds, including the entire viewport, trigger,
group, inline item and avatar. Compare the real trigger text, image name,
group and button names, focus and collapsed state. Cycle the same instance
from 16 to 120 px, vary stack/spread and count (including 99 and 100),
then return to its initial configuration. Compare decoded RGB between
the first and final keyboard-focused states in both renderers.

The initial size replay xl5zzws5 used paint order. The focused Next
button drew after the trigger, so the script measured Next for the
trigger. In this fixed fixture node IDs preserve template order.
After sorting, e2eraaog against rfmBd3 recorded 52 steps per profile
and zero geometry error, with 17 visual failures. No pixel limits changed.

For controlled overflow require exact request history, dialog presence,
expanded state, focus and member order in all four profiles. Reject the
first open and the first close, then accept each repeated request.
Measure default-open separately, including restoration with no prior
trigger focus. These are behavioral checks and do not change crop gates.

The count-trigger test placed the stack ring on the wrapper in
overflow372. Moving the ring to the button while keeping spacing on the
wrapper reduced 17 failures to eight in mravrsgp. The remaining 28 and
56 px cases involved the experimental equal-radius normalization.
Against 672adab, which clamps only values above the radius limit, the
same sweep passed (a6g9ls06, 4 × 52 steps, 208 boxes, maximum error 0).
In oesq0539 the dialog accidentally lost its overflow-visible declaration
during the size changes, clipping the shadow and causing 216 visual
failures. The layer declaration is restored in overflow374.

Run `node avatar_overflow.cjs` from tools/reference for the visual
fixture. For the two interaction-only fixtures use `--behavior` with
`--initial` or `--controlled`. Each action requires five equal DOM and
Chrome accessibility readings. These runs have no pixel verdict.
7DxviQ dark 2x frame 5 and Cp9vqU light 2x frame 2 failed screenshot
stability. Retain both. The controlled repeat 8P2o3s passed the screenshot
sampling rule, and its 36 DOM and accessibility states also match qDoqZG.

The size fix in overflow374 left 14 failures in kjsurac7 against a1MYwx.
All affected the frame after an outside press. The white focus shadow
replaced the stack ring when the trigger regained focus. Keeping both
shadows in overflow376 passed all four profiles in hm3kvke5 (61 steps
each, 52 frames total). The size sweep 0dg5sm_h passed 52 steps per
profile. Both used CLI365 with radiusbound 672adab.

The first controlled replay 66i3gigy hid the tooltip when the parent
declined the first open request. The initial replay ahsuiekt moved
forward from the document start after dismissal without a previous
focus target. Both failures affected all four profiles. The reverse
probe uses `node avatar_overflow.cjs --reverse --behavior` and compares
against the Portal sequence independently.

### RatingDisplay acceptance before native measurement

Use the pinned React components in Chrome en-US, both themes at 1x and
2x. Require five equal screenshot samples, exact image names and focused
Next button, one star in compact mode and max stars otherwise. Compare
each root, star and visible label edge within 1 CSS px. In each box
and the viewport allow at most 1% of physical pixels with any channel
error above 8. The first and last screenshot must match within each
renderer. Keep failures for half steps, count formatting and custom names.

### Interactive Rating acceptance before native measurement

Replay ratings.cjs in Chrome en-US in both themes at 1x and 2x.
Freeze five identical screenshots per action. Require exact focus,
radio and group names, checked states and change history, including
a rejected half-step request. Compare the group, each item and input
edge within 1 CSS px. Compare each of those regions and the viewport
at the RatingDisplay threshold of 1% of pixels above 8 channel levels.

### Rating direction gates before native measurement

Use Rating from Fluent UI React 9.75.0 in Chrome. Freeze five identical
screenshots per state, in light and dark at 1× and 2×. Toggle the nested
provider LTR → RTL → LTR while keeping local LTR and RTL controls. Hover
both halves of star four in each provider direction and leave the group.
Require exact labels, checked radios, focus, restoration, and reference
hit targets. Check each group, star and radio edge within 1 CSS px.
For the viewport, each exact box and each box expanded by 4 CSS px,
allow at most 1% of pixels to differ by more than 8 on any RGB channel.

Run `node rating_direction.cjs` from `tools/reference`, then
`python -B tools/rating_direction.py "$CLI" git "$REFERENCE"` from the
workspace root. The offline suite is `rating_direction`.

With Ruvue 247fc9b and Ruvis 06a8e35, i9W6V1 against q0soe1p7 passed
144 steps and 36 frames on a single ratings host. All 2,124 boxes matched
exactly. Ten viewport pixels exceeded 8 across the batch, with a maximum
channel difference of 10. The worst exact region had 0.125% above 8 and
the worst expanded region had less than 0.05%. All four profiles restored
the initial screenshot. The fixture checks input geometry and preview
with the pointer. It leaves selection changes to the interactive suite.

### Follow-up results for avatar groups and star ratings

Gallery 0tnpdyft (CLI366, d648fc7) passed four profiles of 630 steps
each. Compared with ugkpvnue, 112 of 136 PNGs are unchanged. The six
updated views per profile are type, photo, initials, away, online and
restored. This covers the inline Reviewers group before the overflow
trigger was added to the component library.

With CLI376 and 672adab the controlled qDoqZG replay ybujvur0 passed
35 steps per profile. Keep a visible tooltip on rejected Enter until
the parent actually opens the surface. The initial T7O1zc replay
63waeei5 passed 19 per profile. Both check behavior only. A separate
reverse replay 3ct2vnvk against gh6XmB failed all four profiles. See the later dismissal retest.
After an initially open surface closes without prior focus, Shift+Tab
reaches the inline trigger and its tooltip. The React Portal reaches
After without a tooltip. Preserve all eight reported differences.

Run the avatar scripts from the workspace with the CLI, renderer crate
and matching React capture directory as arguments. For avatar_overflow.py
append initial, controlled or reverse for the corresponding behavior
capture. Omit the fourth argument for the default visual run.

In RatingDisplay hyyqc1l5 the label margin also applied to child roots.
Class selectors fixed that layout in xhtz2p29. Remaining failures
involved the count separator and half star. A continuous text run with
two fragments and the full unselected background behind a clipped star
passed in orfvow1i against AoRaIU. The ID reference version k3txzy9j
also passed 36 steps per profile with zero edge error. Accessible names
reference the number spans and omit the separator. The fallback label
is required during mounting. Both versions use en-US grouping.

### List acceptance before native measurement

Use lists.cjs and the installed React 9.75.0 suite in en-US Chrome.
Compare default, navigable and multiple selection lists in light and dark
at 1x and 2x. Require five identical samples per action. Compare every
list, item, checkbox and indicator edge within 1 CSS px. At most 1% of
pixels per box and viewport may exceed 8 in any channel. Require exact
navigation targets, selected and disabled states, group names and event
history. Keep keyboard, checkmark and text clicks distinguishable.

### Rating and overflow integration

From tools/reference run `node rating_display.cjs`, `node ratings.cjs`
and `node rating_assets.cjs`. From the workspace run the corresponding
`python -B tools/rating_display.py CLI RENDERER CAPTURE` and
`python -B tools/ratings.py CLI RENDERER CAPTURE` with the saved folders.
Keep all output under target/rust. The MIT license in react-rating.txt
retains the upstream preview package heading verbatim.

Against 502LYb, kg3aplvy had 111 failures. Four were the script reading
paint order as button order. Sort only the two bookend buttons by y.
The remaining 107 in mzoenpzy followed one wrong ArrowRight from 1.5
to 2.5, which also changed the subsequent log. Ruvue now traverses radio
items in expanded tree order across parents. Keep radio ordering and
compare the whole focused vector to disambiguate repeated names.
An attempted reuse of the radio template under role=img was rejected
by the compiler. A private display star and the interactive RRatingItem
share rating-star.css. Both use the pinned StarFilled path. Interactive
empty stars use StarRegular.

CLI384 with 672adab passed 8g_bfgyn (502LYb, 4 x 82 steps, 2160 boxes)
and etmn90ay (AoRaIU, 4 x 36 steps, 256 boxes), both with maximum
edge error 0. The preceding 382 run 8yyr985s measured interactive
control peaks 4/6/4/5. Full frame peaks were 80/43/131/97. All pixels
over 8 were in the history text between y=245 and 255. The 27-step
standalone display and two Rust library tests also passed.

CLI381 passed avatar-overflow-024024aj and avatar-counts-_m06_dep.
Behavioral replays fzecq6m9 and 10fua7y4 passed. Reverse jj_lt6mv
retains the same eight differences. Gallery preparation with CLI384
reached the 8192 style-combination limit on button.trigger. Move the
font scale to the count span, leaving only border thickness on the
button. The resulting four size profiles passed in tmxoucxz. The overflow
replay _rgmk0yf passed as well. Both reports matched the previous
cases exactly and all 104 PNGs were byte-identical.

## Controlled list follow-up

Use `node lists.cjs --controlled` with the same checks and limits for
single selection. Keep two rejected requests for Blue, acceptance and
repeat activation of Coral, reverse Tab and pointer activation. In hjOsEr repeated activation of Coral
emits the same [C] request and preserves the selection.

## Standalone Listbox acceptance

### Grouped options across direction changes

Run `node listbox_direction.cjs` from `tools/reference` and then
`python -B tools/listbox_direction.py CLI git REFERENCE` at the workspace root.
Use Fluent React 9.75.0 with both themes at 1× and 2×. Switch the provider
from LTR to RTL and back with two local direction overrides. Tab into the
single list, move down and tab to the multiple list. Require five equal
browser samples per state and exact restoration on the return to LTR.
Compare names, roles, disabled and selected or checked states, focus and
active descendants. Measure list, group, heading, option and check slot
edges within one CSS px. Include both a group followed by another group and
one followed by plain options. Check each visible separator across the
full list width, including its ends, with a one-level channel limit on flat
samples. Check long captions, mixed text and disabled checks individually.
Allow up to 1% of pixels above eight RGB levels per region padded by four
CSS px and across each viewport.

On Ruvue `3dd1109` with Ruvis `d5f54fe`, the first capture missed the
second line of a selected option and both separators in each column.
The first list was 31 CSS px too short. The bottom of the next list was
42 CSS px too high. The 1,680 flagged checks include overlapping regions.
After enabling wrapping, matching the provider text alignment, restoring
the disabled check color and rendering separators, all 1,752 boxes and
432 separator samples matched exactly. The 24 frames passed all 1,896
regions with a peak channel difference of eight. Recheck the original
captures with `--recheck NATIVE` without starting another host.

As a separate check, compare frames 3 and 4 from the Listbox, TagPicker,
Dropdown and Combobox default examples against the saved React captures
`DERijF`, `WHgHgO`, `9HFD4t` and `sqznB1`. Verify five equal samples per
frame. Compare the list, group, group label, option and check slot boxes
when present in the reference. Include both the original rectangle and
its 4 CSS px margin. The 32 frames matched all 336 boxes. No pixels
exceeded eight levels inside the original rectangles. Only the outer
Dropdown and Combobox margins exceeded eight, at most 0.011% per region
with a peak of 27. This check covers the listed slots and frames only.

### Single and multiple selection

Use `node listboxes.cjs` under tools/reference. Capture five matching
samples per action in both themes at 1x and 2x with reduced motion.
Compare the entire 480 by 520 viewport and every listbox, group, group
label, option and check slot. Allow at most one logical pixel of edge
error and at most 1% of pixels per region with any channel delta above
8. Require the same roles, names, focus, active descendant, selection,
disabled state and callback history after every action. Keep focus on
the parent while navigating its options. Test keyboard and real pointer
input independently.

Use `node listboxes.cjs --controlled` and `tools/listboxes.py` with
the same flag to replay the identical actions with both parent
selections held fixed. Retain the same visual and semantic gates.
Verify requests against the browser log even when the owner declines
them. An active descendant can move independently of selection.

## Dropdown acceptance before measurement

Run `node dropdowns.cjs` in tools/reference with the locked dependencies.
Use five identical captures at each step, both themes and device scales
1 and 2, reduced motion, en-US and a 480 by 520 viewport. Compare the
full viewport, shell, trigger, expand icon, open listbox, option rows
and check slots. Each edge may differ by at most one CSS pixel. Each
region may have at most 1% of pixels differing by more than eight on
any channel. Compare focus, expanded state, control and active option
references, accessible names, values, disabled and selected states and
the event log after every keyboard or pointer action. Keep failures.

### List and Listbox measurements

From tools/reference run `node lists.cjs`, then repeat with
`--controlled` and `--switching`. From the workspace run
`python -B tools/lists.py CLI RENDERER CAPTURE` with the matching flag.
The switching case changes a mounted multiselect list to an ordinary
list and back. Require the ordinary list to clear aria-multiselectable,
skip its items in the Tab sequence and restore the original values on
re-entry. Use the same thresholds as the other lists.

| React capture | Rust report | Steps per profile | Boxes across four profiles | Regions including viewport |
| --- | --- | ---: | ---: | ---: |
| List QFRdnR | lists-fj6xqo32 | 111 | 1836 | 1944 |
| Controlled hjOsEr | lists-1lvwwop3 | 61 | 600 | 660 |
| Switching 04dHRY | lists-wxgkqew3 | 43 | 368 | 412 |
| Listbox DERijF | listboxes-8843fmg1 | 119 | 2088 | 2204 |
| Controlled 7tTZcH | listboxes-lzc9te1n | 119 | 2088 | 2204 |

The first three reports use the isolated CLI387 and Ruvis 90dc8aa.
The last two use CLI389 and 4fbd49c. All five passed with zero edge
error. Keep the earlier lists-_dpvx9os failure. Missing aria-disabled
in the Rust DOM let Space select Blue. The host now exposes that
attribute. The component checks it before selecting and still allows
keyboard navigation to the row. Plain list items get an accessible
name on focus in this fixture. The single-select listbox omits the
multiselect attribute, which Chrome reports as effectively false.

For standalone Listbox, run `node listboxes.cjs` in tools/reference and
`python -B tools/listboxes.py CLI RENDERER CAPTURE` from the workspace.
Repeat both with `--controlled`. The native run writes one receipt per provider theme
in a light document. Each contains both scales. Use `--recheck DIRECTORY`
for each receipt or `--system-theme` to capture the legacy four-profile
matrix for listbox_batch.py. The multiselect fixture uses the menu
and menuitemcheckbox roles emitted by Fluent. Values are the unique
initials of the fixture labels. The native tree exposes the resolved
active ID, whose suffix is compared with the browser target. Both
controlled selections stay at Blue and Pear while the request log
reaches `[D][A][PM][][B][PM][]`.

React 9.75.0 resolves react-list 9.7.1 and react-combobox 9.17.10.
The corresponding MIT texts and the Fluent System Icons license are
under crates/rufluent/licenses. Workspace code retains MITNC-1.0.

### Gallery after overflow and rating

With the unchanged 8192 style limit, the CLI384 Gallery replay
`gallery-bas0md2b` passed 649 steps per profile. All 112 screenshots
outside Typography matched `gallery-0tnpdyft` byte for byte. The six
Typography states in each profile now include the avatar stack,
overflow trigger, displayed score and interactive half steps. This
is the reference before adding the list page.

### Dropdown closed state and first results

In 9HFD4t, frames 2, 8, 11, 14, 16, 17, 20 and 21 retain a hidden
listbox, four options and four check slots in the browser DOM. Every
box is 0 by 0. None appears in the accessibility tree. The native
paint tree omits them. Check zero browser dimensions, no exposed native
listbox or options and no controls or active descendant on the closed
button. Keep full viewport comparisons and all open popup checks.
The first report dropdowns-_phoc6rz counted these as 96 node-count
differences. The trigger hover stroke differed in 16 more regions.
After the closed-state checks and CSS fix, dropdowns-_b5ulnuj passed
all 103 steps per profile and 768 boxes had exact edges. Its 94
remaining failures were all 2x popup regions. The keyboard log orders
close before option selection. The pointer log has the inverse order.

### Dropdown size and appearance gate

Use `--styles` for a 572 by 420 viewport with three sizes across
outline, filled-lighter, filled-darker, underline and disabled states.
Keep five stable captures per frame, the same edge and pixel limits
and exact names, values, disabled and focus checks. Tab through the
twelve enabled controls and reverse once. Keep each hidden listbox
out of both the paint tree and the accessible role comparisons.

Repeat the same Dropdown keyboard and pointer sequence with
`--controlled` on both the reference and comparison commands.
Hold the selected option at A and the displayed value at Amber.
Compare the complete open and selection request history, including
attempts to select other values and activating an already selected
option. Keep the same viewport, tolerances and four profiles.

## Editable Combobox acceptance before measurement

Run `node comboboxes.cjs` with the locked install. Retain the Dropdown
geometry, stable samples, four profiles and pixel limits. Compare the
input value, selection range, native input and open/selection requests,
disabled options, roles, names, expanded and active state. Record focus
and caret differences separately. Use native text insertion, keyboard
navigation, replacement and pointer selection. Keep the caret visible
in captures. If blink changes a sample, retain that failed run.

## Dropdown and list regression on CLI 396 and Ruvis 7c1c5d7

Use the locked reference install to run `node list_assets.cjs` and
`node dropdowns.cjs`. From the workspace run
`python -B tools/dropdowns.py CLI RENDERER CAPTURE`. Repeat with
`--styles` and `--controlled` on both capture and comparison.

| Capture | Report | Steps per profile | Visible boxes across four profiles |
|---|---|---:|---:|
| 9HFD4t | dropdowns-3wfs4k4c | 103 | 768 |
| Uw3H5j | dropdowns-l6qftiyb | 55 | 2520 |
| RNOoXU | dropdowns-cgsu2qb3 | 103 | 768 |

All edges matched and all regions passed. The positioning package uses
translate3d above 1dppx and translate at lower densities. Applying
`will-change: transform` to the popup above 1dppx resolved the 94
text regions that still differed with the shadow present. The original
limits were retained. All 256 screenshots and case records matched the
isolated candidates. The two Listbox runs (listboxes-osw_gm45 and
listboxes-ni9mc9ah) also matched their 232 previous screenshots and case
records. Native Select passed HMBLYR in selects-rgi8aa8s.

## Editable Combobox results

The first run YZMUli failed screenshot stability at a corner. Preserve
that run. Capture sqznB1 uses actual keystrokes and pauses caret blinking
with CSS while keeping the caret visible. Five identical samples were
required for each of 104 states. Use
`python -B tools/comboboxes.py CLI RENDERER CAPTURE` after preparing
the library and rufluent-comboboxes.

On CLI 397b and Ruvis b39c1e6, comboboxes-1wnbvkz3 recorded 424 issues.
Using the input's automatic height and stretch alignment, accounting
for icon spacing and compositing the list surface at both densities
left eight failures in comboboxes-qutr0bxu. All were the expand button
focus ring on frame 15. With an explicit two-color ring,
comboboxes-g877aj8r passed 107 steps per profile, 708 boxes at zero
edge error and all screenshot regions. The scenario compares ASCII
selection text and caret position. It does not establish equivalence
for UTF-16 offsets on supplementary characters, composition or live
screen-reader announcements.

The formal CLI 400 and Ruvis b39c1e6 rerun produced the same case
records and 104 PNG files in comboboxes-xyhuzqj1. The independent app
passed 21 steps. Dropdown regression dropdowns-9egehvws also reproduced
the 100 previous images and all case records. The combined Gallery
page passed 11 isolated steps. The full Gallery prepare hit the existing
8192-style limit at span.ltr (108 groups, six local variants, 33 inherited
styles). Retain the failure in rufluent-gallery-400.json.

The earlier Gallery with routing but without color choices passed in
Ruvue's isolated audit391 (gallery-45uups8o, CLI 391, Ruvis 4fbd49c).
It ran 673 steps per profile with 36 retained views. Of 136 views
from gallery-bas0md2b, 128 matched byte for byte. The two Tabs states
per profile changed to expose Lists and options. Routing adds two
views per profile. These results do not cover the subsequent page.

## SwatchPicker row acceptance before measurement

Use Fluent UI React 9.75.0 with react-swatch-picker 9.6.4, Chrome,
480 by 520 CSS pixels, reduced motion, light and dark at 1x and 2x.
Require five equal samples per state. Limit each visible picker and
swatch edge error to 1 CSS pixel. For the viewport and each picker
and swatch separately, at most 1% of pixels may exceed 8 in any RGB
channel. Check solid interior colors, group and radio names, checked,
disabled and focused states, selection requests, forward and reverse
Tab, arrow movement and pointer activation against the same run.
Preserve failures and exclude grid behavior from this row measurement.

For the SwatchPicker grid run use the same limits, sample count, themes,
viewport and densities. Include every explicit row in geometry and pixel
checks. Compare grid, row and gridcell names, exact selected state, focus,
cross-row keyboard movement, wrap behavior and the request history.
Use a fixed selected value to verify rejection without losing focus.

## SwatchPicker observations

The row reference YvuyqZ starts on Red even with Blue checked. Right
skips disabled Mint, Space commits Gold, and Shift+Tab returns to the
last focused accent. Initial swatches-0cqdhn8d had 493 regions outside
the limit. Resetting the default button radius reduced this to 203
in swatches-nmdl6oht. Inverted foreground in dark mode is #242424.
Correcting that token and the small checked focus rule left 103 regions
in swatches-ot3cn6h9, all on circular buttons and their group. A shared
outer clip for concentric inset shadows cleared those failures in the
isolated CLI 404 run swatches-tvganovf.

On grid oVOJUI the first run swatch-grid-dkudkgg6 had 84 missing row
names and 78 rounded-edge failures. CLI 404 returned row names Red Blue
and Mint Gold, leaving 78 pixel failures in swatch-grid-po8ah22k.
The fixed Blue selection remains checked on requests for Gold and Mint.
The second row starts at Mint. Horizontal movement wraps through the
linear order. Home and End stay within the current row.

## ImageSwatch and EmptySwatch measurement plan

Use the same four profiles, dimensions, stable hashes and per-region
limits as the row picker. Compare each image or empty swatch separately,
including its edge, and the full picker and viewport. Supply the same
64 by 24 local bands.svg file to both implementations. Check the
square cover crop, dashed border, focus, checked state and callback
history. Activating the empty button must be distinct from selecting
a color or an image. Do not remove the dashed edge from comparisons.

## SwatchPicker size coverage before measurement

Extend the same row acceptance checks to extra-small and large groups,
rounded and circular buttons, and disabled icons at 16 and 24 CSS pixels.
Check the entire button including the icon at rest, hover, key focus,
pointer press and release. Include a controlled initial selection in the
large group. Keep disabled buttons outside the tab sequence.

## SwatchPicker reproduction and outstanding differences

With the locked packages in tools/reference run `node swatch_assets.cjs`
and `node swatches.cjs`. From the workspace use
`python -B tools/swatches.py CLI RENDERER CAPTURE`. Repeat with
`--grid` and `--sizes` on both sampling and comparison commands.

CLI 405 with the listener document borrow correction and Ruvis 56f8339
used the standard data-color attribute. The original E0308 compilation
failure was retained. Row swatches-kizw6q8y passed 4 × 99 steps.
Grid swatch-grid-afbcgxyb passed 4 × 83 steps. Both reported zero
edge error and no regions outside tolerance. The Gallery color page
passed 19 steps separately including the Ocean #0078d4 event payload.

Sizes tnqBYe compared with swatch-sizes-_131jwhe passed 4 × 87 steps
and all geometry and semantic checks. Retain **15 failed regions** at
1x, nine light and six dark. Frames 4, 5, 6 and 10 involve Mint and
frame 17 involves Blue. At both themes the unchanged Chrome swatches
themselves differ from frame 0 at radii 15.44 to 16.51 CSS pixels.
The corresponding native regions stay unchanged. The cause of the
browser redraw difference is unconfirmed. All 2x regions passed.

## Additional editable keyboard acceptance before measurement

With the same Combobox fixture and limits, compare opening with Enter,
Space after navigation, replacing a selection with an unmatched prefix,
clearing via Backspace, moving the text cursor while expanded, Escape
after edits and Tab after a complete match. Retain the initial, focused,
typed and blurred selection ranges. Check every request in order,
including an empty option vector. No change to the 1% region limit.

## Formal CLI 406 and Ruvis 56f8339

All 55 workspace packages prepared, including 53 independent examples,
the component library and Gallery. The three recent examples passed
their standalone scenarios. Seven comparison runs covered 2,548 steps
and 6,956 boxes across light and dark themes at 1x and 2x. The maximum
edge error was zero. All 632 native screenshots matched the earlier
runs byte for byte, including the 15 outstanding size comparisons above.

| React capture | Native run | Steps per profile | Boxes across profiles |
| --- | --- | ---: | ---: |
| sqznB1 | comboboxes-us_4oh26 | 107 | 708 |
| 9HFD4t | dropdowns-1vns572r | 103 | 768 |
| Uw3H5j | dropdowns-homig1hb | 55 | 2520 |
| RNOoXU | dropdowns-pttw8j4s | 103 | 768 |
| YvuyqZ | swatches-lpkwgntr | 99 | 900 |
| oVOJUI | swatch-grid-a6h_5p5k | 83 | 588 |
| tnqBYe | swatch-sizes-xbwnq7a9 | 87 | 704 |

Repeat React captures j6hpEP, UUgZet and 6Q9fe0 reproduced the three
swatch runs respectively. Their 272 PNG and 12 JSON files were identical.

## MenuItemLink acceptance before measurement

Reuse the menu comparison with four anchors and the same two themes,
scales, geometry, focus, event history and regional pixel limits. Require
five stable samples per state. Use same-document fragment destinations.
Check the anchor role, disabled state and literal href. Exercise Enter,
Space, pointer activation, disabled attempts, outside click and an
explicitly cancelled click. Keep the ordinary button menu as a control.

## Integrated Gallery and isolated editing and media checks

CLI 406 with Ruvis 56f8339 passed gallery-qjq_d1xu with 698 steps and
39 screenshots per profile. In each profile 29 of 36 earlier views matched
the CLI 391 run gallery-45uups8o exactly. Lists and routed gained the
Color choices navigation. The other changed views are buttons, menu,
submenu, pinned (badge edges) and numbers (slider edge). New screenshots
cover choices, denim and accent.

Run `node comboboxes.cjs --editing` from tools/reference and
`python -B tools/comboboxes.py CLI RENDERER CAPTURE --editing` from the root.
Run the same pair for swatches with `--media` instead of `--editing`.
Use local bands.svg for the browser route and native background.
SfrhnG and oTitIe produced byte-identical JSON and 84 PNG files.

Isolated CLI 407b and Ruvis 40c202c passed the following checks.

| Reference | Run in mix415 | Steps per profile | Boxes |
| --- | --- | ---: | ---: |
| AoN4kp | combo-edits-5nz_jlbi | 131 | 960 |
| sqznB1 | comboboxes-w4gm1kom | 107 | 708 |
| SfrhnG | swatch-media-b68wb0tf | 83 | 336 |

All edges matched and all regions met the original criteria. With a
permanent transform hint the first editing revision still had 40 failing
regions when the caret disappeared. Using the high-DPR hint alone
produced 120 failures. The combined run includes the renderer's caret
overlap correction. For EmptySwatch the original 16 failing regions
at keyboard focus were resolved by separate white and dark borders.
Shared color styles reproduced all 272 earlier row, grid and size
screenshots including the 15 outstanding regions. The media comparison
covers a local SVG, uniform dashed edges and a square button. Hardware
background-image rendering and external image retrieval are unverified.

## Links and badge regressions

Run `node menus.cjs --links` from tools/reference and
`python -B tools/menus.py CLI RENDERER CAPTURE --links` at the root.
CLI 417 and Ruvis fc93b9e passed iIK7gd with 4 x 252 steps and 108
screenshots (links418, menu-links-st8mj5c_). The ordinary menu control
naBr4I also passed 4 x 202 steps. The first replay failed step 246
because the listener document had no href. A class-based experiment
allowed dismissal but left 90 differences. The accepted version reads
the anchor's actual href, preserves keyboard focus on pointer movement
and settles each reopen for the same duration as the initial open.

CLI 406 exposed 46 failing badge regions against 4GnRuu in
badges-hv2zwjcj. Independent outline and border variants both passed.
The chosen absolute border layer matches the upstream decorative
pseudo-element. All four native images in badge420/badges-lw_zreeb
matched the older badges-2i665gf5 byte for byte. The test requires a
noninteractive hidden stroke matching each of the 75 badge bounds.
The generator reads the original color tokens. Verify it with
`node badge-css.cjs --check` from tools/reference.

## CLI 420 regression replay

Ruvis fc93b9e and CLI 420 reproduced the isolated results for badge,
menu link, image and empty swatch, row and grid swatch, swatch sizes
and both Combobox matrices. All eight reports matched on cases and
issues. All 704 PNG files matched byte for byte, including badge
diagnostic images. Seven matrices passed. The size matrix retained
all 15 failing regions at 1x. The thresholds are unchanged.

The CLI 420 slider rerun (sliders-ox39lxjl) reproduced all 40
slider421 images and all case metrics. Gallery wq4yojve ran before
the slider focus change. Each of four profiles passed 717 steps
and captured 41 views. Buttons, menu, submenu and pinned views
again matched the CLI 391 captures byte for byte.

## DataGrid acceptance before measurement

Use the default cell navigation mode with three columns, three records
and a header. Require five matching Chromium samples per state for
each light and dark profile at 1x and 2x. Check Tab in both directions,
arrow navigation at edges, Home and End with and without Control,
Enter, Space, hover and pointer activation. Compare accessible roles,
names and focused cell. Permit at most one CSS pixel per box edge.
Check every cell, row, group, grid and the viewport separately with
at most 1% of pixels exceeding eight levels in any color channel.
Keep all mismatches and the original thresholds.

Use the same checks for an explicit narrow 228px grid and a separate
intrinsically sized grid. Keep the same pointer coordinates. In each
case use the browser's actual focus path, including clicks outside
the narrower grid. Check wrapping independently from width allocation.

Check small and extra-small at full width with the same thresholds.
Use the center of body rows one and two for pointer activation in
each density. Expect 34px and 24px minimum body cell height, with
the header at least 32px. Record row divider and focus coverage.

For selectable grids compare each row and cell's selected state,
indicator roles, names and checked or mixed states. Compare the
sequence of selection requests exactly. Include a header toggle,
clicks on row text and indicators, arrow navigation and Space.
Keep the same per-region pixel, stability and edge limits. Include
indicator input boxes and the complete viewport in both modes.

### DataGrid results

Capture with `node datagrid.cjs` under tools/reference. Replay with
`python -B tools/datagrids.py CLI RENDERER CAPTURE` from the root.
Pass the same optional switch to both commands.

The Rust comparison runs one matrix per explicit Fluent theme, with both
scales in each matrix. Keep the document light in both runs to match the
browser outside the provider. Sorting examples mount their provider in
`SortFiles.rv`. The capture retains each themed template digest and the
full viewport, including the area below the grid.

| Width or size | Reference | Native replay | Largest edge error, CSS px |
| --- | --- | --- | ---: |
| Full width | FW861p | jvgwyuqw | 0 |
| --small | QBJx2I | f0c9b58k | 0 |
| --extra-small | qeq7M7 | t7uc_loc | 0 |
| --narrow | 88ll3e | g2d0td_7 | 0 |
| --intrinsic | VGpAWm | ns5junl2 | 0.010422 |

CLI 426 and Ruvis 1ae0a4b passed all five grid427 matrices. Each
ran 107 steps per profile. In total these compare 540 frames,
10,260 layout boxes and 10,800 pixel regions including viewports.
The first full-width run (sqe1us92) reported 456 differences with
the focus outline inside the cell. Applying the outer rounded
outline cleared them without changing geometry.

The intrinsic case originally measured 48px from
padding alone (gjcq_gz_). Explicit text wrapping alone did not
correct this (a_xszduv). Measuring the flex items' content before
distributing width restored the browser's 227.140625px. Both
narrower layouts then had eight failed checks at frame 26. The
second press hits empty space in the parent.
With the sequential focus starting point before that subtree,
Shift+Tab now leaves the page unfocused in both hosts.

In the controlled multiselect fixture keep Draft selected. Compare
the full proposal history even for repeated rejected toggles. Check
the mixed header and row indicators after each input against the same
visual and semantic limits as the uncontrolled fixture.

### Split menu group

Run `node menus.cjs --split` from tools/reference. Replay with
`tools/menus.py CLI RENDERER REFERENCE --split` using the same menu
geometry and per-region pixel limits as the basic menu. Require the
named group, adjacent items sharing a top edge, matching focus and
event history on each step, including repeated horizontal arrows
at both ends, disabled actions, pointer activation and outside click.

For `--split-multiline` use the same keyboard, pointer and visual
checks. Add a second line on the first command. The initial prediction of a centered
32px neighbor failed against Chrome itself. In this pair of ordinary
commands, both MenuItems call setMultiline and the second writes
false. All four reference profiles in hRl0Dg show equal 46px heights.
Require that observed layout. The 32px centered trigger rule applies
to a submenu trigger, which skips the second write.

### Base grid and workspace verification

Local CLI430 (53D05EEE) with Ruvis 1ae0a4b prepared the library,
Gallery and 54 examples. The locked offline workspace tests and
Clippy for all targets with warnings denied passed. The five grid
reports 0z1r74jz, ll8pcjuj, jlwpte9a, 8jgv7e55 and adp9oqd7 cover
default, small, extra-small, narrow and intrinsic layouts. The
nonselectable replay in grid433 matched their cases and 540 PNGs
byte for byte. In the Gallery run o3os1apd on the equivalent
isolated CLI426, all four profiles passed 736 steps each.

### Data grid selection results

Use the same mode on both sides, for example
`node datagrid.cjs --multiselect` from tools/reference, then
`python -B tools/datagrids.py CLI RENDERER REFERENCE --multiselect`
from the repository root. The two other modes are `--single` and
`--controlled`. Preserve the reference directory printed by Node.

| Mode | Chrome reference | Rust candidate (grid433) | Boxes | Max edge error in CSS px |
| --- | --- | --- | ---: | ---: |
| Multiple | YSd3Y7 | gipcak9q | 2916 | 0.005219 |
| Single | sDOx0v | bnt_wdnk | 2808 | 0.005219 |
| Controlled multiple | nJiviJ | ueoe4uqt | 2916 | 0.005219 |

CLI431 with Ruvis d8c6d64 passed 107 steps per theme and scale for
each mode. The single selection header keeps a
44 by 0 CSS pixel cell in the grid order without painting a control.
Dropping that cell shifted the column comparisons (y90obng5).
With a controlled mixed header, the original projection (voiskt2n)
failed 96 checkbox comparisons. Chromium clears the native
indeterminate property on activation. The Fluent indicator remains
mixed when the application rejects the request. The revised checkbox
keeps these states separate and reapplies the native property on
reentry into mixed state.

### Split menu verification

CLI431 and Ruvis c316bf4 passed 260 steps per profile for each
split fixture (split443, yfxf_iia and bmfdc4_b). The plain variant
also ran 33 steps in a submenu per profile. Captures jK60dV and
3zvXiB add computed flex and pseudo-element styles. They reproduce
all 208 PNGs and the earlier state records from 6KZHxz and hRl0Dg.

The scoped pseudo-element trial 76irw5nc did not produce a separator.
A decorative span recovered the 1px rule and 4px gap. In 7jiyvd4c,
a zero-length basis left the menu 14.171875px too narrow for a long
subtitle. Chromium reports a zero percentage basis for the first
item. Using that basis restored the measured width with no fixed
panel size. Neither trial changes the menu thresholds.

### Navigation baseline

Run `node nav.cjs` in tools/reference and repeat with `--small` and
`--controlled`. Use the local fragment only. Record keyboard entry,
arrow behavior, link and button activation, disabled input, pointer
press and release and reverse Tab. Check each role, accessible name,
current page, disabled state, focus and complete selection history.
Test light and dark at 1x and 2x. Require at most one CSS pixel of
edge error and at most 1% of each control region (4px margin) above
8 levels of RGB error. Check the divider in its own padded region.
Keep failures separately. Fragment navigation itself is out of scope.

For `--categories` and `--exclusive` apply the same geometry and
per-region limits at rest with reduced motion. Check expanded state
and visible item order, source-order Tab, Space and Enter requests,
and whether a collapsed category marks its selected child.

For `--locked` reuse the category thresholds and actions. Keep Files
expanded, Teams collapsed and All teams selected while logging requests.
The parent declines updates to both expansion and selection.

CLI444 (C4C28C94) and Ruvis c316bf4 passed the three selection and two
split-menu matrices again. All 532 screenshots and case records matched
the verified runs. Gallery gallery-9tpn4147 passed 745 steps per profile.
Compared with matrix439/gallery-4zy_10yk only the submenu view changed
in each profile after the 0% flex basis fix (164 of 168 images identical).

For inline NavDrawer and its tabbable variant apply the same Nav limits
to the viewport, navigation landmark, individual items and indicator.
Capture static open state after settling. Check Tab entry and exit,
vertical arrows with wrap, disabled skipping, Home, End, Enter and Space.
Compare current page and selection history at every step.

For `--apps` use the Nav thresholds on the viewport, the static
entry, the app button, the local link and the hamburger. Check Tab,
Enter and Space, actual mouse down/up and callback history. The static
entry must be absent from the interactive AX roles and skip Tab.

For `--split` retain the same limits on individual primary and
secondary buttons including the hidden pin target. Compare visibility
after focus and hover at rest, Tab order and independent requests.

### Nav results on CLI444 and Ruvis 172287f

Run `node nav.cjs <mode>` in tools/reference, then
`python -B tools/nav.py <cli> <renderer> <reference> <mode>` at the root.
Use the generated reference directory. Keep Chrome 159 and Fluent
9.75.0 pinned for these comparisons.

| Mode | React run suffix | Rust run suffix | Steps per profile |
| --- | --- | --- | ---: |
| --medium | Dr5XXq | 8erox7s4 | 103 |
| --small | UaU2vx | q00aw_i8 | 103 |
| --controlled | JTuWUB | jhdlw98u | 103 |
| --categories | DTBFI2 | vhjz2ihd | 87 |
| --exclusive | 8h2RC0 | eo3b8m_t | 87 |
| --locked | mvsrpT | jv_ou29l | 87 |
| --drawer | hfd3F6 | zz5o15ys | 63 |
| --tabbable | 7rIW73 | 9yv9jc11 | 63 |
| --apps | tKI3qv | 2jnb7f7y | 91 |
| --split | TihIN9 | bmp939gk | 75 |

Four profiles passed per mode, 872 frames and 5,648 boxes with zero
edge error. The layered subitem groups need clipping, including the
selected marker. Before the renderer distinguished opaque backing from
partial coverage, nav449 still had 16 over-limit crops per category
mode on the single-item group. Dropping the compositing hint regressed
the two-item group. The final renderer also excludes text touching
transparent corners. No item count or name controls text rendering.

Drawer nav453 inherited ordinary drawer defaults and missed geometry
by up to 177.59375 CSS px. The revised selectors restored navigation
spacing. Moving the transparent end border to the landmark eliminated
the remaining 1px width difference. The final gate checks header, body
and footer separately. The permanent inline sample does not test
transitions or modal focus.

The first split sample retained 18 failures during dark pointer presses.
Separating the pressed background of the split container from hover on
the primary action fixed them. Pinning leaves the page selection intact.
The independent Pin and Hamburger icon audit found at most two pixels
above 8 per icon at 1x and none at 2x.

### Standalone Toast gate

Pin Fluent 9.75.0 and Chrome 159. For light and dark at 1x and 2x
require five identical screenshots per settled state. Compare native
edge coordinates within 1 CSS px. Require at most 1% of pixels with
maximum absolute RGB channel error above 8 in each toast padded by
12px, each inner region padded by 2px and the full viewport. Compare
button names, active focus and action history exactly. Standalone
Toast does not exercise the Toaster live region or automatic dismissal.

For inline Toaster reuse standalone Toast profiles and limits, including
each 12px outer crop and 2px inner crop. Also gate the list and item
rectangles within 1px, AX names, descriptions, actual focus and button
activation history. Use persistent items and a separate timeout test.
Observe the live region separately from visible contents. Keep the
clock and evidence for timing independent of screenshot capture.

### Inline notification placement gates

Use eight persistent items at the six Fluent positions. Keep the default
bottom-end position implicit. Cross LTR and RTL provider directions with
local LTR and RTL content, then return to the initial state. Require
unchanged list and item order, accessible names and descriptions, button
focus, stable native item identity and exact restoration. Check each
list, item, toast, title, body and button against the 1 CSS px edge limit.
Apply the Toast gates above to the viewport and each component. Also
compare the 4 CSS px margins and sample flat backgrounds within one level.
Keep the existing timer and announcement suites separate.

Run `node toaster_placement.cjs` from `tools/reference`, then
`python -B tools/toaster_placement.py "$CLI" git "$REFERENCE"` from
the root. Recheck with `toaster_placement`.

Ruvue 247fc9b and Ruvis 06a8e35 completed 84 steps and 20 frames in
four profiles. The first capture (dfV2LV against qa6c3exv) had 24
failing regions. The absolute toolbar with automatic stacking was
obscured by the later provider on the native host. Giving the toolbar
an explicit stacking level of one in both examples preserved all 20
browser images and changed only the button region on the native side.
Keep the original case for the renderer's stacking investigation.

In the second capture (mUoFKP against 1letzii5) all 780 edges and
background samples matched, including both center positions. List and
item names, descriptions, node identity, focus and restoration passed.
All viewports passed. Four of 780 regions still failed the original
pixel limit. With an LTR provider and local RTL content, the Folder
shared body at 1× had 104 light and 89 dark pixels above 8. At 2× the
Export ready body had 372 light and 355 dark pixels above 8. Both runs
gave the same four results. Track the English sentence endings with
Ruvue and Ruvis under `toaster1334`. Keep the original limits.

The targeted replay (mUoFKP against 3a_l6_ei) used Ruvue `3dd1109` and
Ruvis `d5f54fe`. It kept the explicit toolbar stacking level, the 306
frozen source files, all 24 reference files and the original scoring
rules. The independent dialog change stayed outside this replay.
All four failing body regions cleared. Across 160 text lines with 4 CSS px
of extra space on each side, 2,480 pixels above 8 fell to zero, including
two beyond the right edge. Those expanded text crops matched exactly.
All 780 boxes and 320 flat samples matched in 84 steps and 20 frames.
The largest channel difference across the full frames was 7. No region
crossed its limit. This replay leaves the automatic stacking case open.

### Toast observations

From tools/reference run `node toast.cjs`, then at the repository root
run `python -B tools/toast.py <cli> <renderer> <reference>` with the
printed directory. Standalone a55Uk0 against rda6rbon on CLI444 and
Ruvis 172287f passed 35 steps per profile, 36 screenshots and 612
boxes with zero edge error. The separate corner audit still measured
a peak channel difference of 34 on Undo at light 1x.

Run `node toast-clock.cjs` in tools/reference to sample the actual
animation clock independently. Chrome run Iz950o reported a 1.2s
animationend duration in all four cases. Focus and both hover cases
kept the same paused animation time across two samples 1100ms apart.
This includes hover with pauseOnHover false on the pinned package.

For inline Toaster add `--live` to both commands. On CLI475 and
Ruvis 172287f, OF17Hq against _9g6gd35 passed 55 steps in each of
four profiles, 56 screenshots and 492 boxes. Maximum edge error
was 0.015625 CSS px. All 56 screenshots matched the earlier xagrv65e
run byte for byte. Standalone crptrmg5 also matched all 36 rda6rbon
screenshots. Earlier native captures missed grayscale text on the
composited items. The final item uses a transform compositing hint.
Small corner errors remain within the region limits.

The live test also runs 61 independent steps across six clock cases.
Check visibility at 1199 and 1200 ms, pause after 400 ms with 800 ms left
while hovering, focusing or both, and verify the 3000 ms default and
600 ms override. The earlier worker failure while closing a focused item
was reproduced with only a synchronous focus request and a parent update.
The component waits for removal and checks that focus has not moved
before focusing a surviving sibling.

An instrumented Scene::announce run in Ruvis target/joint-input/toast472
queued five simultaneous items. The first ordinary item, two urgent
items in order and the remaining ordinary item were delivered at
0, 500, 1000 and 1500 ms. The duplicate of the first text was omitted.
A newly added item was silent with focus inside and dispatched with
focus outside. Earlier toast467 read an absent data attribute after
layout, lowering the urgency of Upload. The current component takes
explicit urgent IDs. These checks cover dispatch only. Actual speech
output and coordination across multiple Toaster instances remain open.

### Gallery after inline notifications

CLI475 and Ruvis 172287f completed 801 steps in each of four profiles
in `gallery-0ddqabi7`. Of the 45 previous views per profile, 44 matched
`gallery-jrxu9q64` byte for byte. The pinned budget screen now includes
Refresh calendar above Back to navigation. The added calendar notice
view covers the second notification path. The ten standalone Nav
suites passed again. The Gallery comparison measures changes between
native builds. React comparisons use the separate component fixtures.

### Nested Tree gate

#### Tree indentation and persona rows in both directions

Run `node tree_direction.cjs` in `tools/reference` and then
`python -B tools/tree_direction.py "$CLI" git "$REFERENCE"` at the root.
Use light and dark at 1× and 2×. Switch the provider from LTR to RTL and
back while one tree inherits direction and two trees override it locally.
Use a three-level hierarchy, open and closed branches, regular and small
avatars, blank and populated descriptions and a wrapping title. Check the
row order, accessible labels, levels, expansion, focus on Reverse and
restoration of the first frame. Require five equal browser samples.
Compare each layout, media slot, avatar, name, description, disclosure and
icon against the original browser coordinates. Allow one CSS px per edge
and one channel level per flat background sample. Limit pixels above eight
levels in any channel to 1% of the viewport and of each region including
its 4 CSS px margin. Keep text and icon failures separate.

With Ruvue `3dd1109` and Ruvis `d5f54fe`, four profiles shared one
development host for 48 steps. All 1,272 boxes and 216 background samples
matched in 12 frames. Choosing alignment and generated initials from the
local direction had reversed 48 of 180 initials and triggered 287 checks
including overlapping regions. Following the provider for both cleared
all 287. The local direction still determines the order of the slots.
All 180 initials matched, including the single K for the four-part name.
The 42 remaining pixels above eight levels were confined to disclosure
icons at 2×. The peak was nine and the largest regional share was 0.125%.
The first frame returned exactly in each profile.

The compiler also rejected intermediate selector and avatar styles with
`RV9001`. The selection control and media slots now set their own text
alignment. Keep the original compiler limit of 8,192 lookup entries.
Ruvue tracks the parent style combinations under `tree1337` and `tree1338`.

#### Open and closed branches

Use Chrome 159 and Fluent 9.75.0 in light and dark at 1x and 2x.
Require five stable captures per settled state. Check the tree, each
visible tree item and group and each item layout within 1 CSS px per
edge. In the viewport and each of those rectangles padded by 2 CSS px,
allow at most 1% of pixels with any RGB channel error above 8. Require
identical accessible names, nesting levels, expanded states, focus and
open requests after each key and pointer action. Check the medium and
small sizes and controlled rejection independently. Record generated
IDs without requiring identical values across engines.

For persona layouts use the same Tree limits, also measuring every
media slot, avatar, main line and description separately. Exercise
32px and 24px avatar inheritance, branch disclosure and focus.

For controlled nested single and multiple selection retain the Tree
gates. Include every visible selector input and indicator, each padded
by 2 CSS px. Check Space, pointer activation, ignored requests,
checked or selected values, labels and actual focus on the input or item.
Do not infer selection from the background color.

After updating the selection container for the direction fixture, the
single and multiple selection examples passed on Ruvue `3dd1109` and
Ruvis `d5f54fe`. The two examples covered 856 steps and 216 frames.
All 5,832 boxes matched exactly, including the inputs and indicators.

For FlatTree keep the nested Tree visual thresholds, action sequence
and checks for both sizes. Require a flat sequence of visible siblings,
matching one-based levels, positions and set sizes, no nested group,
and correct navigation back to the declared parent after expansion.

### Reproducing the Tree comparisons

After preparing the component library and the tree example, run
the following commands from the workspace root. Use the first output
directory in the replay command. Both commands compare all twelve modes
at 1× and 2× in both themes.

```text
python -B tools/tree_suite.py CLI git
python -B tools/tree_suite.py CLI git --replay OUTPUT/report.json
```

The `git` argument uses the workspace revision and checks the generated
host against it. Use `--case multiple` for just the multiple-selection fixture. The suite
includes the ten modes below plus `reset` and `shared`. Replay verifies the
saved reference hashes before running the native scenarios. Each native
log starts with the directory containing its report and difference images.

Tree retains its 2px checks. Popover retains the unpadded element checks,
2px arrow checks and shadow mask. Both also check the viewport and clip
4px margins to visible pixels. An individual region fails if more than
1% of its pixels differ by more than 8 in any RGB channel. The reports
include the count of pixels with any difference, and the grayscale PNGs
under `diff/` store the largest absolute channel difference per pixel.

On CLI847 with Ruvis 2298281 the twelve Tree modes passed 4,752 steps
and 1,200 frames, with 18,576 additional 4px regions. The default,
position-context and arrow Popover fixtures passed 1,620 steps and 156
frames against iVyWqo, A1m3di and bvs9D6, with 964 additional regions.
Re-running the unmodified popovers.cjs --arrows on Chrome 159.0.8154.113
produced tt2z76. All 52 PNGs and four state files matched bvs9D6 byte
for byte. We rescored saved native frames for the extra margin checks.

Keep the alternate arrow capture qJtaVT separate. The two native runs
had identical PNGs. The alternate browser capture differs from bvs9D6
on 28 frames despite matching item bounds and state. It fails the 2px
and 4px arrow checks on light 1x frames 7 and 9 and dark 1x frame 9
(5, 7 and 7 pixels over 8 respectively). All six failures remain
in the alternate comparison. The capture difference is unresolved.

Use the pinned reference dependencies in tools/reference. Run
`node tree.cjs --flat` and pass the printed output directory as
an absolute path to `python -B tools/trees.py CLI RENDERER REFERENCE --flat`
from the workspace root after preparing both packages. Replace the flag
on both commands with one of the following modes.

| Mode | Reference suffix | Main check |
| --- | --- | --- |
| --medium | j5VQdg | Expand and collapse |
| --small | MKikkY | Compact row height |
| --controlled | TJQ0aR | Refused expansion |
| --persona | 1EdMHg | Two lines and 32px media |
| --persona-small | AgCvN0 | Compact rows and 24px media |
| --single | N8lLeZ | Unnamed radio navigation |
| --multiple | I0Iln9 | Input clicks and Space |
| --locked | u97Act | Refused check changes |
| --flat | VTLhJn | Direct siblings and parent lookup |
| --flat-small | aeZQ4J | Compact direct siblings |

Run `node tree-keys.cjs` to record the two additional key paths.
Replay medium-keys.json on App.rv and controlled-keys.json on Controlled.rv.
The two 55-step scenarios cover reverse entry and return, typeahead
and clamped ends. Retain the [Tree license](../crates/rufluent/licenses/react-tree.txt)
and [icon license](../crates/rufluent/licenses/fluent-icons.txt).

Earlier captures remain in the ignored output directories. The first
full run had 780 visual misses plus four button order errors caused
by reading paint order during focus. Compare buttons by source template.
The row outline follows keyboard navigation. Collapsed groups unmount.
In the selection runs, a mouse-focused selector must not acquire the
outer row ring after an arrow key. The original single-selection run
missed the move from Archive to Tokens. Chrome lets arrows navigate
unnamed radios independently of checked-value exclusivity. After that
fix, hover text and overlapping layers still differed. Ruvis d73b3b5
accounts for opaque local backings and clipped input focus overflow.
The original selection fixtures on CLI494 then passed 4 × 107 steps
each with 8,748 measured boxes and 324 frames in total. See
tree499/target/rust runs xv6mam55, uwjj58wx and 3n3wfc5s.

The shared item implementation uses optional integer position getters.
The missing values caused a scalar conversion error on CLI494. CLI499
and d73b3b5 passed all ten modes under tree501/target/rust, with 4,280
steps, 1,080 screenshots and zero edge error over 17,208 boxes.
The default consumer passed 21 steps and both key paths passed 55 each.
A passing region can still contain individual antialiasing differences.

### Color slider gate

Require five identical Chrome frames at each state, in light and dark
at 1x and 2x. Check each picker, range input, rail, thumb and slider
within one CSS pixel per edge. Compare the viewport and each box
expanded by three CSS pixels. At most 1% of pixels per region may
differ by more than eight in any RGB channel. Check range values,
bounds, accessible names, orientation, focus, rendered HSV and request
count through keyboard and pointer operations. Test controlled acceptance
and rejection separately.

Run `node color-sliders.cjs --accepted` and `node color-sliders.cjs --locked`
in tools/reference. Use the serial GPU captures Yfn4qf and DIE21j.
Chrome uses one raster thread, disables partial raster and completes all
compositor stages before drawing. Require five identical samples per state.

Keep the default Chrome attempts Jnr27l and jdukES (unstable light-2-10,
gradient RGB variation up to one level) and rmRsiL (unstable light-2-3).
All 37 previously stable accepted images and 30 locked images from Jnr27l
and rmRsiL match the corresponding serial captures byte for byte.
Software rasterization TvnreU and oOdnDT also stabilized the five samples
but changed thumb edges. Retain those captures as diagnostic comparisons.

Apply the same gate to `--vertical` before testing. Use a 380 by 500 viewport,
300px tracks and the same keyboard sequence with vertical pointer targets.
Apply the same gate to `--standalone` with three independent controls.
Check the output color of the last changed slider and all three range values.

The offline `--alpha` profile uses a shared color with hue, opacity and
inverted transparency controls. Use the same four profiles, sample count,
actions and thresholds as `--accepted`. Block network requests and record
the Fluent checkerboard URL in each case. Compare the actual fallback
with no image. This does not cover a loaded checkerboard.

For ColorArea use `--area` and `--area-locked` with the same thresholds
and a 380 by 500 viewport. Compare the picker, surface, handle, both input
rectangles, their names and orientation, focus, percentages, HSV history
and event count. Test arrow keys, Tab in both directions, Home, End, and
dragging inside and outside both edges. Require five identical images per
state after the same 600ms wait as the offline alpha capture.

The first area sequence reaches Before before Home and End. Preserve it
for traversal and drag coverage. Run `--area-keys` separately with the same
gate to exercise both axes at their limits while their inputs hold focus.

### Tree root reset gate

Keep the nested Tree thresholds for two named roots, different sizes,
branch expansion, keyboard traversal and a pointer entering the inner root.
Check the nested root, its levels and the surrounding siblings separately.

### HSV and alpha verification

Run `node color-sliders.cjs --MODE` in `tools/reference`, then run
`python -B tools/color_sliders.py CLI RUVIS CAPTURE --MODE` from the repository root.
Use the directory printed by the capture. Keep the serial raster settings
and all five hashes per state. The retained references are accepted Yfn4qf,
locked DIE21j, vertical QOirAp, standalone WuSCS6, alpha DYnj7o, area ES0vaq,
area-locked vm42BN and area-keys OvyOHL.

CLI514b and Ruvis 7e2c680 passed all eight scenes across light and dark at
1× and 2× (3,360 steps, 848 images, 8,560 boxes, maximum edge error 0.5 CSS px).
The initial serial comparisons recorded 318, 361 and 424 pixel failures for
accepted, locked and vertical. Rounded gradient clipping, local translation
and circular shadow sampling fixed these. Removing the duplicate range
submission on release cleared 32 history failures after controlled rejection.
Earlier probes also caught an absent optional hue, range tab order and the
area comparator indexing a pseudo-element as a thumb. For the second area
input, the DOM declares vertical while Chrome exposes horizontal to accessibility.

The first alpha capture ez8D2d varied by one channel level at 2× in frame 9.
After 600 ms settling time the serial captures were stable. The offline browser
blocked transparent-pattern.png. This comparison tests the transparent gradient
without the external checkerboard.

Gallery n_rnatc1 passed its interaction checks but changed 420 pixels above
threshold in the Finish review label at 1× per theme against 0ddqabi7.
A separate Chrome drawer reproduction confirmed the earlier rendering.
Ruvis 6641f10 restored the label by accounting for shadows outside the layer.

### Table resize handle gate

Before capture require five byte-identical settled Chrome images per state
at 1x and 2x, light and dark. Allow 1 CSS px on each table, header, cell
and handle edge. At most 1% of pixels may exceed 8 per RGB channel in
the viewport and each of these boxes padded by 2 CSS px. Check the thin
vertical line separately by its center color. Require exact width, click
history, focused control, exposed separator label and value text. Cover
20px keyboard steps, Shift precision, dismissal, hover and pointer drag.

Run `node table-resize.cjs` from `tools/reference`, followed by
`python -B tools/table_resize.py CLI RUVIS RECORDING` at the workspace root.
Include an unsortable column with a focusable resize handle. Keyboard focus
on that handle must outline its header even though the header has no sort
button. Check the top and left outline strokes, column fills and handle
center within one RGB level. Retain the original 2px comparisons and add
the clipped 4px regions under the same 1% limit. Recheck sortable headers
with `python -B tools/tables.py CLI RUVIS SORT_RECORDING --sort`.

### Resize handle direction

Run `node table_resize_direction.cjs` in `tools/reference`, then
`python -B tools/table_resize_direction.py "$CLI" git "$REFERENCE"` in
the repository root. Use `table_resize_direction` for offline checks.
[ResizeDirection.rv](../examples/tables/src/ResizeDirection.rv) crosses
both Fluent provider directions with both local table directions. The
table direction orders the cells. The provider selects the physical
edge of the first column and the side of the handle centerline occupied
by its one-pixel rule. Test hover, keyboard focus, width changes and
return to the edit button in both themes at 1× and 2×.

Use five identical reference images per state and the original resize
limits. Retain both 2 and 4 CSS px margins. Sample the rule and both
neighbors at the midpoint, and check the header focus outline. Check
geometry even when the handle is transparent. Require exact width,
separator visibility and accessible value when exposed, focus and image
restoration. Check the DOM width string separately. During resizing,
Chrome exposes the pixel count in the first column header name and an
empty value text on the focused separator.

With Ruvue `225b3fb` and Ruvis `81cb7bc`, one host ran 604 steps across
144 frames. The initial comparison mistook the DOM width attribute for
the separator's accessible value in 80 states. Collecting Chrome's
accessibility tree reproduced every reference image byte for byte. The
recorded native trees matched the header names and separator values in
all four direction pairs. Both the initial and corrected scores had
the same 1,728 region measurements. The 960 color probes matched exactly.

All 864 boxes were within 0.5 CSS px. In each of 96 visible states the
rule covered one extra CSS pixel at the bottom. The header was 32.5 CSS px
high on both sides, while the handle was 32 in Chrome and 32.5 in Ruvis.
These endpoints account for all 240 pixels above eight levels. The
largest affected fraction was 0.139%, within the 1% limit. Ruvue received
the containing block measurements under `table1329`. Ruvis traced the
extra half pixel to the collapsed bottom border included in the cell
padding used to position the handle. Preserve the full cell geometry and
the original endpoint measurements for a targeted check.

### Independent nested roots

In tools/reference run `node tree-reset.cjs` and repeat with `--shared`.
From the workspace run `python -B tools/trees.py CLI RUVIS CAPTURE --reset`
or use `--shared` for the repeated item value. Chrome 159 and React 9.75.0
produced identical images for WjTiNE and hX05Fe. The scripts also compare
level, implicit selection, focus, names and expansion. An earlier attempt
lost the remembered inner Tab stop in frames 5, 6 and 14. Both reports
retained 155 failures. The fixed CLI519 and Ruvis 6641f10 run passed 472
steps and 120 images with zero edge error. The two additional Both.rv
scenarios passed 21 and 27 steps. Multiple reset siblings and deeper
independent roots remain outside this comparison.

The formal CLI517 and Ruvis 6641f10 run repeated all eight color scenes
(3,360 steps, 848 images and 8,560 boxes). The default and disabled entry
points passed 18 and 16 steps. Gallery pmm3oipx passed 837 steps per
profile. All four overlay screenshots matched 0ddqabi7 byte for byte.

### Tag picker gate

Capture five stable Chrome frames for each settled state in light and
dark at 1x and 2x. Require exact role, name, focus, input value, active
option, disabled and selected states, and request order. Limit each
visible box edge to 1 CSS px and pixels above 8 RGB levels to 1% per
viewport and per box with 3 CSS px padding. Retain the editor caret.

#### Tag picker option media and secondary content

Run `node tag-picker-details.cjs` in `tools/reference`, followed by
`python -B tools/tag_picker_details.py CLI git REFERENCE` in the workspace.
Compare equal-width LTR and RTL pickers using the button trigger and a
controlled empty selection. Include plain text, media alone, secondary
content alone and both slots. Cover three avatar sizes, a disabled person,
a wrapping name and a wrapping description. Check each trigger, list,
option, media, avatar, primary label and secondary label separately. Apply
the Tag picker limits above and check the same regions with a 4 CSS px
margin too. Check the two trigger names, focus, expanded states, option
names, active descendants and selection requests while moving through both
lists. Require five equal Chrome samples at each state. Keep the original
reference and record every difference.

Chrome 159 recording `tag-details-web-0K5Owg` and the Rust host in
`picker1343/stage/target/rust/tag-details-igq2npmv` used Ruvue `3dd1109`
and Ruvis `d5f54fe` on the native side. The initial implementation moved
the active option to Ada when the parent kept Alex in the list. This
affected eight frames in `picker1342`. Resolving the active option after
the list update cleared those differences. All 1,328 measured boxes across
64 frames matched exactly and the largest channel difference within the
boxes and margins was 3. The full frames retained four pixels above 8 on
the top corners of the two controls in every 2x frame, 128 pixels total.

The companion button run `tag-picker-button-ibozv83s` passed 188 steps
and 240 boxes, including removal of the chosen option. The editing run
`tag-picker-editing-jkrlkp_s` matched all 152 boxes and semantic checks.
Keep its 28 pixel failures against `tag-picker-web-xgnEAl` in the strict
report. In 14 frames at 2x the empty editor and its enclosing control
both exceeded the limit. The placeholder sits one physical pixel lower.
For diagnosis, Chrome with the process and page both at 2x matched the
native input exactly in the first two frames of both themes. The original
page-only reference and thresholds remain in force. See `picker1343`
under `target/rust/integration932` for the original checks, `placement.json`
and `dpr.json`. Use `--recheck` with the corresponding capture directory
to verify a saved run without starting a new host.

### Formal nested tree and resize evidence

CLI526 with Ruvis 6641f10 passed both reset captures (472 steps,
120 frames) and Gallery u5nyyyi1 (850 steps and 49 pictures per
profile). Compared with pmm3oipx, each profile added bookmarks and
changed only workspace-files. Workspace tests and strict Clippy passed.

Run `node table-resize.cjs --no-selection` inside tools/reference, then
`python -B tools/table_resize.py CLI RUVIS CAPTURE` at the workspace root.
WQSPhI uses user-select none in the consumer. CLI533 with ad83520 passed
412 steps and 624 boxes with maximum edge error 0.5 CSS px. All 104
images in 10bg2czy matched the independent Ruvue and Ruvis runs.
The 24 earlier failures included missed ancestor clicks after releasing
outside the handle. Fixing those left 16 hover line differences in
frames 17 and 18 until hover was recomputed after layout. The separate
IPd6xc capture with selectable text still differs during drag, including
the selection highlight and click suppression. Keep that case open.
Chrome exposes an empty separator AX value text and includes the
pixel count in the column header name during keyboard resizing.

### Carousel gate

Use pinned React 9.75.0 in Chrome with motion reduced. Capture the
settled carousel only after slide positions stabilize and require five
identical captures for every state in both themes at 1x and 2x. For
each painted card, viewport, navigation control and full frame, allow
at most 1% of pixels above 8 RGB levels. Include a 3 CSS px margin
around visible boxes, intersect slides with the viewport and compare
edges within 1 CSS px. Require exact page requests, focused and
selected roles and labels, disabled states and exposed panels. Keep
automatic rotation and intermediate animation samples separate.

### Resize and TagPicker results

CLI538 with Ruvis ad83520 reproduced WQSPhI in table-resize-_zasyqgx.
All 412 steps, 624 boxes and 104 pictures passed with maximum edge
error 0.5 CSS px. Gallery g31_a2uj still lost focus at step 660 after
Escape. The isolated resize app passed its 87 steps.

The isolated CLI545 and Ruvis cecf385 run in picker549 compared
1,408 boxes and 312 images over 1,244 steps. All edges matched and no
region exceeded the gate. From tools/reference run
`node tag-picker.cjs MODE`, then from the Rust workspace run
`python -B tools/tag_picker.py CLI RUVIS REFERENCE MODE` with the
new capture directory. The recorded modes and local reference suffixes
are `--tags` WHgHgO, `--caret` CLvMhZ, `--editing` xgnEAl, `--pointer`
qfSYiD, `--locked` nHSksu and `--button` SkvYIH.

The picker keeps DOM selected distinct from the native accessibility
selection that follows focus on an unmarked option. The popup has both
an ownership relation on the wrapper and a controls relation on the
editor. The earlier pointer capture in picker548 exceeded the pixel
limit on the hovered dismiss icon in eight regions. The later run uses
the compound brand hover and pressed tokens on the dismiss target.

### Carousel timer gate

Keep the settled image gate for thumbnails and both autoplay button
states. Use a separate virtual clock for a 4,000 ms autoplay interval.
Check exact pressed state and index request history immediately before
and at deadlines, through hover, restart and explicit stop. Keep focus
on the initiating button and reject duplicate or premature requests.
The timing check does not score intermediate animation frames.

CLI554 and Ruvis cecf385 reproduced all six TagPicker reports on the
workspace sources. All 312 native PNG files and case metrics matched
picker549. The 17-step independent consumer and the width scenario
passed. The latter measured both owner and popup at 350 CSS px, then
268 CSS px after resizing. The Gallery build also exercises the tag
dismiss target outside a local theme provider, which needs a fallback
when the compound brand tokens are absent.

### Carousel capture notes

The first Chrome runs (7q3ojs and bwvoag) failed the five-frame
stability check on light 2x after Space. One edge column of the moving
slide still changed. Keep those records. Stable runs wait 1,800 ms,
settle finite animations and count six fresh unchanged positions per
action. From tools/reference use `node carousel.cjs` with one of
`--basic`, `--navigation`, `--circular`, `--images` or `--autoplay`.
The local captures are jHZzoP, Z2aTdK, ZmFnhM, xcndc3 and 8T1Mqx.
Autoplay uses a long interval for button screenshots. Run
`node carousel-clock.cjs` separately for the default 4,000 ms interval.
DtcfRX observed requests 1, 2 and 0 across both themes and scales.

Gallery x32s83cp with CLI554 and cecf385 passed 874 steps per profile.
The resize handle returned focus after Escape. Relative to u5nyyyi1,
42 of 49 existing screenshots per profile were unchanged. Messages and
contrast include the resize handle. Choices, denim, accent, gold and
navigation include the new reviewer route. Reviewers is a new view.

Carousel also uses `--locked` (1VTl2n) and `--pointer` (MmJHI1).
Pass a capture directory and matching mode after CLI and renderer to
`tools/carousel.py`. Use `tools/carousel_clock.py` for DtcfRX.
CLI552 and Ruvis 1ba0f8e in carousel566 passed 1,552 steps, 392
screenshots and 5,328 box checks with zero edge error. The clock
suite added 120 steps and 60 state reads. Preserve the original
clipped group, button geometry and hover failures. The Gallery
probe gal564 passed its interaction checks but exposed part of the
preceding slide. The component now uses a distinct card class and
the Gallery checks both edges of the selected slide.

CLI569 with Ruvis 1ba0f8e and the distinct slide class reproduced all
392 screenshots byte-for-byte. Cases matched for each of the seven
matrices. The 60 timed states also matched. The original CLI554
workspace test failed with E0433 because generated editor selection
code expected a direct dependency on ruvue-runtime. Keep the consumer
dependent on ruvue alone and regenerate with CLI569 before testing.

### TeachingPopover gate

Compare standard and brand appearances at both scales and in both
themes. Require five matching captures for each settled state.
Limit edge error to 1 CSS px and pixel counts above 8 RGB levels to
1% per whole frame and per visible box padded by 3 CSS px, including
the arrow. Require exact dialog and button names, focus, modal and
expanded states, opening and closing requests and footer actions.
Retain all keyboard dismissal and focus return differences.

Capture with `node teaching.cjs --default` and `--brand`. TJQR9n and
MevdTh contain 16 states per profile. In the first native probes the
pointer of the surface lacked its clipped border. The original
teach567 measurements retain those failures. The rotated tip uses a
45-degree transform. For continuous CSS geometry, compare the layout
center and the projected side length (width + height) / sqrt(2) with
getBoundingClientRect. Keep the native raster bounds in each report
alongside the pixel comparisons. In particular, the raster box begins
at x=271 for the light 1x sample while the CSS edge is at x=272.004.
A comparison of these different quantities had produced 1.004 px.

On CLI569 and the e6266a7 SVG candidate, teach572 reduced each 252-step
suite to pixel differences. The default surface retains six event-log
differences. The brand variant retains these and 20 arrow failures.
The dialog names, focus loop, expanded states, callbacks and modal
flags matched. Outside controls remain present in the raw native
tree. This result does not test screen-reader isolation.

### TeachingPopoverCarousel gate

Use the same frozen teaching surface geometry and raster limits for
the numbered footer and the navigation footer. Compare the visible
card, page count, selected tab, accessible names, keyboard focus and
the ordered value, finish and dismissal callbacks after each action.
Keep inactive cards out of the active tab sequence. Require five
identical reference hashes per state across all four profiles.

### Overflow gate

Measure upstream Overflow, OverflowItem, OverflowDivider and
OverflowReorderObserver together. Use the pinned browser at 1x and
2x, light and dark, with five identical captures at each settled
width. Require exact item visibility, divider and menu visibility,
button names, keyboard focus, and source order after reordering.
Check visible boxes within 1 CSS px per edge. Use the same per-channel
threshold of 8 and maximum 1% differing pixels for each visible box
padded by 3 CSS px and for the complete frame. Retain failed runs.

The isolated over582 run paired CLI571 with client571 (08b35da).
EAOtmJ (end), 5m8Sfj (start), SvPdw6 (reorder) and apLKwP (vertical)
passed 848 steps, 1,808 box comparisons and 216 screenshots across
the four profiles. All measured edges matched exactly. At 420 px,
reordering the middle pair exchanged Edit and Copy while retaining
Save, Undo and More 2. The pinned item remained visible at 130 px.

The first vertical reference rKbHTk stalled at the fourth state on
Chrome. Its first three captures are retained. The vertical example
now applies flex-shrink: 0 to the buttons and the menu trigger, so
the measured heights remain intrinsic while Overflow hides items.
The vertical rail uses 200, 160, 110, 80, 52, 160 and 200 CSS px.
The horizontal examples keep the original button styles.

### Context provider gate

Render providers directly inside flex rows without extra layout boxes.
Compare sibling order, direct child count, focus and accessible names
through dynamic size changes, nested overrides and return to the outer
context. Require exact semantic values, edges within 1 CSS px and at
most 1% of pixels over 8 RGB levels for the whole frame and each box
padded by 3 CSS px. Require five matching captures per state for both
themes and both scales under reduced motion.

For field and radio contexts also require the correct description,
required, invalid, disabled and checked states, including both Tab
directions and group skipping. Keep the same geometry, frame and
region limits for both layouts.

### Provider measurements and replay

The existing `providers.cjs` and `tools/providers.py` are for themes.
The nzWvpb replay produced identical bytes to PYJmA9 in all four JSON
files and all 20 PNGs. For context scopes, run `node context-providers.cjs`
from tools/reference, then run `python -B tools/context_providers.py CLI
RUVIS REFERENCE` in the repository root after preparing rufluent and
rufluent-providers. The first attempt bNGUs8 had inconsistent frames at
light-2 state 5. The serial raster capture byuog5 passed all five samples
per state. The standalone test checks 4, 2 and 3 immediate children on
both size changes. CSS display:contents alone retained extra DOM parents.
CLI585 with c2fc4ba and bare slot roots passed 188 steps, 528 geometry
checks with zero edge error and 48 screenshots (providers-bo9kqfu4).

For the current Rust checks, pass the locked CLI, `git` and the existing
reference directory to `context_providers.py`, `rating_context.py` or
`tree_context.py` under tools. The default uses explicit webLight and
webDark providers in the same light document as React. Keep the separate
`--system-theme` experiment distinct. Replay each capture from the suite
report with `--recheck <capture>`. Match the outer boxes of skeletons, stars
and tree rows by unique fixture IDs, including the branch disclosure area.
Require both the original 3px and the additional 4px margins as well as
the viewport. Each region retains its own 1% budget above eight RGB levels.

The separate form-providers-web-znj278 experiment is still open. On the
intrinsically sized row, native auto layout measured only 18/38 px with
the current editor rules. Removing the two width declarations in an
isolated copy measured 156/202 px against Chrome 163/219 px. Retain
form-providers-aj9uk7rm (88 geometry and pixel differences). The field
and radio prototypes are not included in the public provider count.

### Teaching and overflow replay

Use Node in tools/reference to run teaching.cjs (--default, --brand),
tour.cjs (--navigation, --count) or overflow.cjs (--start, --end,
--reorder, --vertical). From the repository root run `python -B
tools/teaching.py CLI RUVIS REFERENCE MODE` for either teaching script
or `python -B tools/overflow.py CLI RUVIS REFERENCE MODE` for overflow.
Pass one mode at a time. Prepare the kit and the matching consumer
rufluent-teaching or rufluent-overflow first.

The teaching comparison keeps the original 3 CSS pixel regions and
checks the same boxes with a 4 CSS pixel margin clipped to the viewport.
Both must pass the 1% threshold independently. Each frame in
`report.json` records the count above 8 and the peak difference for
each region. The matching `pixelCounts` entry gives the exact number
of nonidentical pixels and the region area. The `diff` directory stores
the maximum absolute RGB channel difference per pixel.

The CLI847 and Ruvis 2298281 replay used five identical Chromium
samples per frame. All four modes passed the original checks and the
expanded margins.

| Mode | Frames | Steps | Measured boxes | Maximum edge error (CSS px) | Regions at 4 px |
| --- | ---: | ---: | ---: | ---: | ---: |
| --navigation | 56 | 220 | 808 | 0.484375 | 808 |
| --count | 52 | 204 | 624 | 0.375 | 624 |
| --default | 64 | 252 | 592 | 0.484375 | 592 |
| --brand | 64 | 252 | 592 | 0.484375 | 592 |

The teach580 comparison uses CLI574 and Ruvis 45bfd32. The event log
retains the original three text runs with preformatted whitespace. The
previous history differences disappeared in all four profiles. The
navigation focus indicator now uses the measured offset. All four
scenarios passed geometry, focus and callback checks.

| Mode | Reference | Steps | Boxes | Max edge (px) | Pixel violations |
| --- | --- | ---: | ---: | ---: | ---: |
| Default | TJQR9n | 252 | 592 | 0.484375 | 0 |
| Brand | MevdTh | 252 | 592 | 0.484375 | 20 |
| Navigation | DkWgIR | 220 | 808 | 0.484375 | 0 |
| Count | IJx22Z | 204 | 624 | 0.375 | 18 |

The brand arrow retains eight outlying pixels per open frame at 1x
in both themes. The count footer also differs at 1x. The first page
number starts at x=262.3203125 versus Chrome x=262.328125. The earlier
results and these failures remain under the original limits.
The AX candidate filters outside actions during an active modal trap.
This was tested at the AccessKit layer, without an external screen reader.

CLI583 with c2fc4ba passed the combined consumer smoke tests (17 overflow
steps and 267 teaching steps) and the 30-step Gallery route including
the second teaching card, focus return and hidden command IDs. The
preceding full CLI569 Gallery run 911cnus1 passed 886 steps per profile.
Compared with x32s83cp, only the reviewers view changed and the schedule
view was added. Both ends of the active slide were checked for bleed.

Table contexts reuse the static table gate, including all three
densities, hover, narrow layout and restoration. Row and column keys
are read by the consumer to resolve cell text. Native table structure,
cell labels, column indices, dimensions and pixels must still match.

Run `node tables.cjs --providers`, prepare rufluent and rufluent-tables,
then run `python -B tools/tables.py CLI RUVIS REFERENCE --providers`.
L9rOtU against CLI585 and c2fc4ba passed 164 steps, 228 measured boxes
and 24 screenshots with no edge or threshold violations (07g1lrrr).
The example uses native table elements and string IDs only.

### Portal gate

Check the physical outlet, button source order in the resulting DOM,
actual focus, accessible names and trigger callback order. Check both
directions of Tab, activation, a changed destination and remount.
Source context must survive a clipped parent. Compare visible edges
within 1 CSS pixel, require five identical reference frames and allow
at most 1% of pixels over 8 RGB levels in the viewport and each box
with 3 CSS pixels of padding. Use light and dark at 1x and 2x.

Navigation contexts use the same provider gate. Compare aria-current,
aria-expanded, category status text and the forward and reverse focus
sequence in expanded and collapsed views. Apply the same geometry and
pixel limits at both densities.

The overflow regression also runs `examples/overflow/src/Insert.rv` with
`examples/overflow/Insert.json` (34 steps). Insertion and removal replace child
size subscriptions at a fixed rail width. Changing the inserted item's width
must recalculate visibility. Empty command feedback occupies no line box.
The four reference matrices ran 848 steps across 216 images with no geometry
or threshold failures after the empty feedback line was removed.

## Rating item context gate

Use the provider gate with five identical Chrome captures per state. Measure
all six star boxes and both buttons (one CSS pixel per edge). Compare the
viewport and every box padded by three CSS pixels, allowing at most 1% of
pixels with channel error above 8. Require identical ordered radio values,
accessible names, focus and checked state at both densities and in both
themes. A read-only set has no radio controls.

## Form and navigation context results

For a Rust-only replay, use the existing frozen directory for each recorder.
Pass the pinned CLI, `git` and the matching directory to the checker.
The following checks share the explicit provider theme and independent
3px and 4px crop budgets. Use `--recheck <capture>` on each of the two
captures listed in the suite report to rescore offline. The legacy
system-theme experiment remains available with `--system-theme`.

| Checker under tools | Reference | CSS viewport | Additional checks |
| --- | --- | --- | --- |
| form_scopes.py | form-providers | 580×360 | Field and option wrappers, controlled values, validation and nested defaults |
| identity_context.py | identity-context | 580×420 | Label relations, explicit IDs, stable suffixes and scope restoration |
| menu_context.py | menu-context | 580×360 | Disabled items, trigger context and dismissal history |
| page_context.py | page-context | 580×360 | Selected tabs and delegated clicks |
| portal.py | portal | 580×420 | Mount destination, focus and logical event history |
| nav_providers.py | nav-providers | 580×360 | Current item, expanded state, injected status and focus |

The form checker records the separate eleven-step `Default.rv` run under
`preflight` in the light capture. Rechecking that capture also verifies the
default selection history. The dark capture only exercises the controlled
form. The counts below refer to the earlier runs identified by CLI version.

From tools/reference run `node form-providers.cjs` and `node nav-providers.cjs`.
After preparing rufluent and rufluent-providers, supply CLI, renderer crate
and the respective reference directory to `tools/form_scopes.py` and
`tools/nav_providers.py` in that order. The form reference covers 44 states
across light/dark and 1x/2x. It checks native field widths of 163 and 219
CSS pixels including the outer border, label and hint references, invalid,
required, disabled and controlled radio choice. All 172 steps passed with
CLI598 and size589. A separate 11-step Rust scenario checks six snapshots
of default selection across nested contexts and a regular group.

Navigation with CLI589 and size589 passed 316 steps of geometry, focus and
semantic checks. Keep 24 pixel failures at 2x for the controls around the
animated group. Chromium merged the focused sibling into the layer covering
Settings and changed text antialiasing. Ordinary category, exclusive and
small navigation passed all four configurations after restoring the 46px
subitem indentation. No pixel threshold was changed.

Run `node rating-context.cjs` in tools/reference and pass the reference
directory after the CLI and renderer paths to `tools/rating_context.py`.
The light/dark 1x/2x run passed 172 steps and 352 edge comparisons with
zero geometry error. The existing interactive rating matrix also passed
328 steps. The provider demo uses the built-in star paths and numeric labels.
Custom React icon constructors and label callbacks are outside this check.

## Tab and swatch context gate

In unwrapped contexts check forward and reverse Tab order, no implicit
selection on arrow keys, controlled selected and checked states, disabled
items, and values after resizing. Require two direct tabs and three direct
swatches. Use five identical reference frames per state in both themes at
1x and 2x, one CSS pixel per edge, and at most 1% over eight RGB levels
per viewport and per button padded by three CSS pixels.

## Accordion context gate

Check both item contexts with explicit controlled state, the outer context
with a normal item, disabled skipping, projected child order, focus, event
sequence and visible panel text. Use both themes at 1x and 2x, five stable
captures per state, a maximum edge error of one CSS pixel and no more than
1% above eight channel levels for each button and panel with three pixels
of padding and for the viewport.

## Message and menu heading context gate

Require both groups to resolve their accessible names from their own visible
titles, follow changed IDs and drop stale references. Preserve the direct
child count, Tab sequence and selected action. Use both themes at 1x and 2x
with five identical captures per state. Each visible group and button must
stay within one CSS pixel per edge. At most 1% of each region padded by
three CSS pixels and of the viewport may differ by over eight channel levels.

## Announcement behavior gate

Record actual ariaNotify arguments separately from DOM fallback mutations.
Check direct call order and normal/high priority, scoped override and
restoration, duplicate batch replacement, whitespace, priority and FIFO
order, the 0 and 500 ms boundaries, clear and unmount. Preserve focus and
the visible controls. Do not infer speech output from an API call or AX event.

## Reproducing context and portal tests

From tools/reference run each recorder. Pass the generated directory as the
third argument after the CLI and Ruvis crate to the corresponding Python tool.
Prepare rufluent and rufluent-providers first. All four configurations ran
against Fluent UI 9.75.0 with the gates above.

| Recorder | Tool | Steps per configuration | Result |
| --- | --- | ---: | --- |
| option-contexts.cjs | option_contexts.py | 91 | 92 images, zero edge error |
| accordion-contexts.cjs | accordion_contexts.py | 63 | 64 images, zero edge error |
| label-contexts.cjs | label_contexts.py | 43 | 44 images, zero edge error |
| portal.cjs | portal.py | 115 | 116 images, zero edge error |

The labels comparison normalizes surrounding whitespace in accessible names.
The message title contributes a separator inside a message body only.
The portal example explicitly forwards the click as a component event and
stops propagation in its receiver. With ordinary DOM bubbling the observed
sequence was PD then PDPD, compared with React PS then PSPS. The explicit
receiver reproduces PS then PSPS. Both orders remain distinguishable in the
example. The baseline exercises two stable ID destinations and a clipped source.
It does not test replacement of a destination node or CSS inheritance across
different themes.

## Drawer and dialog contexts

Record none, top, middle and bottom scroll states and restoration. Check
title ID changes, accessible group names, focus, both separators, headers
and footer. Use both themes at 1x/2x, five stable frames per state. Maximum
edge error is one CSS pixel. Limit each padded region and viewport to 1%
over eight channel levels. Check separator rows separately, unpadded.

Run surface-contexts.cjs and compare its output with tools/surface_contexts.py
using the same CLI, renderer and reference arguments as the contexts above.
The browser selects a Fluent theme within a light document. The default
comparison uses that same document and two explicit provider themes.
The header and footer use stable fixture IDs to distinguish them from the
group, its text and its button. Recheck each capture with `--recheck`
and the per-theme directory. Use `--system-theme` for a separate comparison
with the window theme controlling the whole canvas.

The four configurations each passed 31 steps, including dynamic title ID
changes, with zero edge error over 32 captured states. The provider accepts
explicit scroll state. Physical scrolling is outside this scenario.

Run node announce.cjs in tools/reference and pass the emitted directory
to tools/announcements.py after the CLI and renderer arguments. Direct.rv
checks ten individual priorities, a nested override, and two bursts.
For offline scoring, append `--recheck <announcements-directory>` to the
same Python command. Keep both linked captures and their original scenarios,
reference files, component sources and host receipts together.
Announce.rv compares the first post-frame batch and the 499 and 500 ms
observations. The fallback reads the priority heap in array order. In this
fixture Done precedes Share and Export even though Export was queued first.
Sequence numbers expose burst sizes and the last submission. The native
snapshot retains that submission when the DOM fallback clears its region.
These checks cannot establish delivery of all intermediate AX updates or
speech output.

## Standalone carousel context

Require two direct children, exact roles, names, selected state and focus,
and matching History after each action. Compare five stable captures per
state per configuration with at most one CSS pixel per edge and at most 1%
of pixels over eight channel levels in the viewport and each padded box.

## Listbox and legacy combobox contexts

Pin separate selection and legacy open/size consumers. Require exact AX
roles, names, checked or selected state, disabled state and focus. Check
three direct children and five stable captures. Use both themes and scales,
one CSS pixel per edge, at most 1% over eight levels per padded box and
viewport. Exercise pointer selection, disabled rejection and keyboard mode changes.

## Independent tree contexts

Check nested size override, restoration, branch rotation and focus. Require
five stable captures per state, five direct children, exact button names
and focus, a one CSS pixel edge limit and at most 1% of pixels over eight
channel levels in each padded region and the viewport, both themes and scales.

## Independent menu contexts

Require identical focus, accessible menu item and button names, disabled
state, direct child count and close history. Compare five stable captures
for each state, in light and dark at 1x and 2x. Allow at most one CSS pixel
per box edge and 1% over eight levels per padded box and viewport.

## Data grid context

Verify a standalone three-cell row. Switch the outer focus mode and keep
the inner cell tabbable. Require exact names, focus and cell positions, and
three direct children. Compare both themes at 1x and 2x with five stable
captures. Maximum one CSS pixel edge error and 1% over eight levels per
padded box and viewport.

## Positioning context

Use the existing popover baseline and its unchanged limits for three
scoped configuration functions. Override only the middle anchor from
above to below-start. Retain the original focus, history and pixel gates.

## Inline popover context

Require exact expanded state, button and group names, focus and child
count. Five captures per state, light and dark at both scales. Maximum
one CSS pixel edge error and 1% over eight levels per padded box and viewport.

## Identity and initial render

Require initial and ready states, renderer scope restoration, stable generated
suffixes, prefix updates, explicit ID precedence, unique label relationships
and focus. Compare each padded control and viewport with five stable captures,
both themes and scales, at most one CSS pixel per edge and 1% over eight levels.
Check context selection separately from DOM stylesheet rehydration.

### Standalone provider reproduction

Run the named recorder under tools/reference, then pass the CLI, renderer
and emitted directory to the Python tool under tools. Each case uses four
configurations. The following candidate runs matched every measured edge.

| Recorder | Comparison | Steps per configuration |
| --- | --- | ---: |
| page-context.cjs | page_context.py | 39 |
| box-context.cjs | box_context.py | 82 |
| tree-context.cjs | tree_context.py | 31 |
| grid-context.cjs | grid_context.py | 47 |
| surface-popover.cjs | inline_popover.py | 31 |
| position-context.cjs | popovers.py with --position-context | 135 |

Pages delegates clicks to the owner using the tab role. The legacy combobox
scope carries separate state from ListboxProvider. The tree fixture sets
selectionMode to none explicitly. An earlier partial React context without
this field rendered radios. The grid fixture uses row mode to remove cell
tab stops, with a nested cell-mode override. RPositioningConfigurationProvider
overrides supported RPopover placements. It does not execute arbitrary
JavaScript option transforms. The inline example uses a caller-owned toggle.

### Menu and render context coverage

Run menu-context.cjs with menu_context.py and identity-context.cjs with
identity_context.py. Both use the same CLI, renderer and reference arguments.
All four configurations passed 64 and 31 steps respectively with zero edge
error. Restricting focus elevation to standalone items cleared four nested
menu regressions on the Copy and Paste entries.

IdPrefixProvider is exercised through RField. Explicit control IDs win.
Legacy controls using independent ID allocators have not all migrated.
RSSRProvider exposes the initial render until the post-frame callback.
This models a native lifecycle only. RRendererProvider passes renderer
identity to descendants. The Rust host compiles CSS ahead of time and does
not implement Griffel stylesheet insertion, cache rehydration or switching
between browser documents. No server HTML hydration was tested.

## Presence group

Drive completion callbacks explicitly for reproducible order. Require exact
item order, enter/stay/exit phase, preserved identity across moves and
cancelled exits, stable focus and child count. Include removal with and
without a surviving anchor. Use five stable frames per state and configuration,
a one CSS pixel edge limit and at most 1% of pixels over eight channel levels
per padded row and viewport in both themes and scales.

Run tools/reference/presence_group.cjs and pass the resulting directory to
tools/presence_group.py after the CLI and renderer arguments. With CLI653 and
Ruvis 9caea84 the four runs each passed 47 steps with zero edge error.
The consumer keeps the keyed rows in Rust and passes visibility and entry
lists through RPresenceGroup. It advances exit callbacks explicitly. This
tests membership and identity, leaving motion duration and easing to the
individual animation. See crates/rufluent/licenses/react-motion.txt for
the upstream Fluent motion license.

## CLI653 integration checks

The formal tools used Ruvue CLI SHA-256
`2A8668BDBA3757C45D8467C9FD3B84D142493EBF9B233B08C1222A4FCE6A6F31`
and Ruvis commit `9caea84035aed64073d5179921a0b868b20cac0c`.
The React catalog maps 256 names against 9.75.0. All 260 Rust exports
have direct example tags. The legacy inventory records 87 original names.
These are source counts. See individual scenario reports for behavior.

The fresh PresenceBadge baseline matched all 16 archived files, including
JSON and images. PresenceGroup now has its own capture and comparison names.
All 52 files from its renamed capture matched the original. Four profiles
passed the badge path audit, the transition matrix, menu and identity
contexts, both trailing and reordered overflow scenarios, and the slider
matrix. The announcement test passed 26 snapshots across direct and
batched delivery. Context suite replay reproduced all 54 files for
PresenceGroup and announcements. A deliberately altered expected hash in
a copy of the report stopped that case before native execution.

The strict comparisons retained these findings.

* Images reported four failed Preview crops, one in each error state.
  Loading, recovery and event order passed.
* Skeletons reported twelve comparisons with two pixels outside the
  circle. The peak outside was 2 for light 1x and dark 2x, and 3 for dark 1x.
  The outside threshold remains 1.
* Swatch sizes retained fifteen pixel differences.
* SpinButton kept the displayed rollback value after Escape. The reference
  DOM retained the last input in aria-valuenow. The ensuing three states
  differed in four profiles. The eight hold-history differences for Limit
  and Rejected were identical in development and release. All 56 inspections
  in each hold scenario agreed on control values.

### Context suite replay

The two batches `lib_he7r` and `3pg5icy3` covered all 19 cases in
`tools/context_suite.py` using CLI653 and 9caea84. The capture manifests
contain SHA-256 digests for 1,058 reference files. The 18 visual cases
produced 984 native PNGs over 4,248 steps. The separate announcement
comparison checked 26 snapshots. Eighteen cases passed. The suite correctly
returned a failure for the remaining navigation case.

The navigation capture `bmXTiH` produced the same 24 failed regions as
`EpOTtU`. At 1x both themes passed. At 2x each theme had 12 text crops
over the pixel threshold. Geometry, focus and request order passed in
all four profiles. Keep the original focus stacking and the original
pixel threshold while investigating layer composition.

The ReviewPages consumer passed all 26 steps in both rust-view and
static-rust with no VM. The first Tab skips the disabled Previous topic.
The next action advances one page. ArrowDown opens Jump to, End selects
the last menu position, and Enter returns focus to the trigger after the
choice. Escape and the Got it button each return focus to Page help.

### Review notes and image fallback

With CLI653, the first Gallery run recorded 914 steps per profile. The
long instruction forced the right edge of the note form offscreen.
Shortening it and checking the return control before and after saving
produced 916 passing steps in each theme and scale. The return button at
(252, 340) measured 596 by 32 CSS pixels. Of 220 screenshots, only the
eight new note states changed between runs. The host announced the blank
note as assertive and the saved note as polite, with consecutive sequence
numbers. See `apps/gallery/src/ReviewNote.rv` and `tools/gallery.py`.

The image consumer now shares the React fixture's provider typography.
The complete four-pixel-padded image crop remains the gate. In the failure
state, `tools/images.py` also reports the 16 by 16 CSS pixel marker and
the rest of the crop separately. The CLI662c and Ruvis 9907922 candidate
matched the alternative text exactly in all four profiles. The original
native missing-image symbol differs from Chrome's artwork. It accounts
for all four failing crops. Pixels over eight numbered 251 and 1,012 for
light 1x and 2x, and 252 and 1,013 for dark 1x and 2x. The other 152
image inspections passed, including the return to a loaded image.

### Formal host refresh

Ruvue CLI680 SHA-256
`EA5824F7BBFD01A4A16B6ED3C3E8E2DED50790A260010FEB8CEEC5345FC1FD42`
with Ruvis `9907922db4b6f3c62a6ea2783559cc184e34fdce` regenerated all
65 packages via tools/prepare.py. All 13 offline workspace tests passed,
as did strict Clippy for all workspace targets. The Gallery matrix ran
916 steps in each of four configurations. All 220 screenshots matched
the final CLI653 run byte for byte. The image comparison repeated the
four failed symbol regions described above. All 24 screenshots and
difference images matched the isolated candidate.

The two tools capture different kinds of evidence. Gallery screenshots
protect previously reviewed Rust output. React comparisons use their own
browser recordings and independently enforce the thresholds above.

### Initial dismissal and sequential focus

Chrome 159 with Fluent 9.75.0, recording `dialog-control-web-VKwDAG`,
reproduced all six `G0H2u6` JSON traces byte for byte. Two additional
paths put an enabled Next and a disabled Unavailable after Allow. Both
Tab and Shift+Tab after initial Escape reached Next. A second Shift+Tab
reached Allow. Reopening via Open restored Open on the next dismissal.
Forward navigation passed through Tabster's trailing dummy element,
while reverse navigation reached the last enabled button directly.

On CLI680 with Ruvis `9907922`, the inline dialog missed Allow on reverse
step 24 and Next on step 14 of both extended paths. Moving the dialog
alone to the end of the document fixed the old reverse case but broke
initial step 24 and action step 19. Moving a manual avatar popover also
lost its anchor. The avatar behavior checker now compares the surface
rectangle against the browser even in runs without reference PNGs.

The CLI687 and Ruvis `babf03a` candidate keeps the inline anchor and
uses the opt-in host extension `tab-origin="end"` on dismissal without
focus restoration. The next sequential move uses the last eligible item
at that moment. This models settled focus only. No Tabster dummy node
or intermediate focus events are synthesized. All eight scenario inputs
matched the CLI680 run byte for byte. All 525 steps passed, including
triggerless, nested and controlled dialogs. The regular `4lBNfE`
comparison passed four profiles of 132 steps each.

The alert case `2cz4Nj` passed 154 steps in each profile and 17 role
changes. The avatar matrix passed 536 steps across four profiles.
The three behavior runs measured 36 surface boxes and the regular run
measured 656 boxes. All edges matched. Drawer reverse recording
`ACzp9W` passed 135 steps per profile with 216 matching boxes. In the
forward recording `lHZL7n` all focus assertions passed, including
Escape, explicit Close and outside dismissal. Eight checks still failed
on Save and Cancel in the full-width drawer at 1x. The light full-open
PNG matched the pre-change CLI680 output byte for byte.

The local CLI688 build (SHA-256
`32CC2F8149863F100CCF380E8B85BB2EB1A003F70F64B4468CD75C90D2B4C285`)
and Ruvis `babf03a` replayed `avatar-reverse` and `control` using
`tools/dismissal_suite.py`. The four avatar and eight dialog reference
hashes matched. All 76 and 525 steps respectively passed. The eight
dialog input scripts matched the pre-upgrade CLI680 comparison.
A separate replay overlapped the host upgrade and failed to decode
the new `tab_origin_end` field. Its results are excluded. Regenerate
all consumer hosts when switching versions.

### Toolbar command changes

Run `node toolbar_reentry.cjs` from tools/reference. From the workspace
root run `python -B tools/toolbar_reentry.py <cli> <ruvis-crate> <recording-directory>`.
The gate requires the exact focus target, command order and disabled
state for all 22 snapshots in each profile. The fixture includes a
ToolbarGroup so observing only direct children misses both mutations.

In `U07alA` the four Chrome profiles agreed. Disabling the remembered
Paste button while outside the toolbar made reverse entry reach Undo.
Re-enabling Paste preserved Undo. Removing Paste when it was remembered
made forward entry reach Copy. Restoring Paste did not steal Copy's stop.
CLI688 with Ruvis `babf03a` failed 44 snapshot comparisons. Clearing
the state on document keydown happened too late for the same Tab action
and produced 64 failures in a separate experiment.

CLI692 and the same renderer passed all 260 steps with the committed
subtree observer. Changes are delivered in batches after a commit.
This covers element order and the disabled attribute. The test does
not establish microtask timing or behavior of nested toolbars.

The unchanged toolbar scenarios passed 93 steps per profile in
`UJ6whm` and 177 per profile in `61uL5j`. CLI693 (SHA-256
`83687F61E1AC46484B1FCC485BE077AB2F121B2B7B3A52DEA40465C87325E1B2`)
and Ruvis `8a71a31` also passed all four profiles of the reentry
test. The prior CLI688 workspace run regenerated all 65 packages,
passed 13 tests and passed strict Clippy across all targets.

### Full-width drawer shadow retest

The shadow geometry used to select text antialiasing was clipped to
the viewport. With a full-width overlay this concealed the translucent
part of the layer. Ruvis `8a71a31` now uses the unclipped shadow extent
for this decision. CLI688 and this renderer passed the four 237-step
profiles of `lHZL7n`, 20 controlled steps and 18 inline steps. All
108 PNGs matched the independent run. Only the two 1x full-open PNGs
changed relative to the older renderer. The eight button checks passed
with the original thresholds.

### Flexible navigation footers and separator coverage

Run `node nav_footer.cjs` in tools/reference, then run
`python -B tools/nav_footer.py <cli> git <reference-directory>` from the root.
The two 188px navigation rails share the same spacing. At viewport heights
384, 604, 264 and 384, the navigation separator stays 1 CSS px tall.
The plain divider grows alongside a flexible spacer. Its heights are
105, 215, 45 and 105 CSS px. Compare both status labels and all four
buttons, both separator boxes, the viewport, and the regions with their
4px margins. The last frame must match the first on the reference side.

At Ruvis `589ab5a` and Ruvue `eb2d0fca`, the two themes and four scales
matched 256 boxes. All 288 regions passed, including the 20 previously
flagged separators. 21 pixels across the full frames exceeded 8, all at
1.25× and all previously present. The existing horizontal and vertical
divider cases passed with a peak of 1. The toolbar replay used the
original `UJ6whm` references. Positioned separators were matched in
static template order. All 19 initial nodes per profile, 372 steps and
4,800 regions matched within the original thresholds.

### Outstanding comparisons after the toolbar retest

These are the last observed failures across several host versions.
Multiple crops, frames and profiles can describe one rendering issue.
The counts do not imply that all other behavior has been tested.

| Scenario | Failed checks |
| --- | ---: |
| Navigation provider text | 24 |
| Brand teaching arrow | 20 |
| Swatch sizes | 15 |
| Skeleton exterior | 12 |
| Popover entrance | 12 |
| Spin value after cancellation | 12 |
| Spin hold requests | 8 |
| Missing image symbol | 4 |
| Popover arrows | 3 |
| Local direction avatar group | 1 |

The popover motion retest on CLI688 reproduced all twelve failures
in `prfj3Z` across 416 steps. All reduced-motion samples passed.

### Replaying the ten tracked comparisons together

Use one prepared workspace throughout each run. Keep the CLI and both
dependency worktrees unchanged. Run these Node captures in tools/reference,
in the order below. Keep the resulting 12 directories under target/rust.

```text
node images.cjs
node avatar_groups.cjs --local-dir
node skeletons.cjs
node swatches.cjs --sizes
node nav-providers.cjs
node teaching.cjs --brand
node popovers.cjs --arrows
node spins.cjs
node spins.cjs --ax
node spin_hold.cjs
node spin_hold.cjs --pointer-clock
node menu_motion.cjs --popover
```

From the workspace root, set `$folders` to the 12 absolute output paths
in that order. Choose an unused index filename under target/rust. The
first command pins all JSON and PNG hashes before checking the host.
Subsequent runs reuse that index without regenerating the browser data.

```powershell
$index = "target/rust/tracked.json"
python -B tools/parity_replay.py $cli $renderer $index --recordings @folders
python -B tools/parity_replay.py $cli $renderer $index
```

The script prints its output directory. Verify that `pending` and `incomplete` are empty
before interpreting `failed_checks`. Exit 1 means at least one strict
comparison failed. Exit 2 indicates an incomplete run or invalid invocation.
The report links to individual failures and retains a log per comparison.
This suite tracks the ten historical failures above. Other tests, including
Gallery and the dismissal suite, remain separate gates.

### AvatarGroup initial size diagnostic

Run `node avatar_cold.cjs "$REFERENCE"` in tools/reference with the absolute
path of a local-direction recording. From the workspace run
`python -B tools/avatar_cold.py "$REFERENCE" "$COLD" "$NATIVE"`, using the
new capture and the regular native comparison folder. This checks five
matching hashes per capture and equal group and avatar geometry.

The normal sequence focuses Resize and presses Enter. The diagnostic
mounts the large size immediately and focuses Resize. In the dark 1x
profile, the two Chromium frames differed by more than eight channel
levels at 36 pixels. Comparing the same native frame with them gave 28
such pixels after Resize and zero on initial mount. All other profiles
had zero in each comparison. Re-recording the standard sequence preserved
all 24 reference PNGs byte for byte. The Resize sequence remains required.

### Swatch repaint diagnostic

In tools/reference repeat `node swatches.cjs --sizes --repaint N` with
N equal to 4, 5, 6, 10 and 17. Each run starts from a fresh page and
stops at N. After recording the normal frame, temporarily cover the
page and remove the cover. Next, temporarily change the swatch fills
and corner radii and remove that stylesheet. Both operations must
restore the same markup, measured rectangles, focus and history.

Run `python -B tools/swatch_repaint.py REFERENCE NATIVE P4 P5 P6 P10 P17`
from the workspace with the original size capture, the normal native
output and the five probe folders. The diagnostic compares Mint large
in the first four samples and Blue large in the last. It checks five
identical PNG hashes for each Chromium sample.

Against tnqBYe, all 20 pre-intervention crops reproduced the reference
within eight channel levels. Covering the page caused no differences
over eight. After changing and restoring the swatches, the light 1x
counts against the unchanged native crops fell from 42/42/42/52/24 to
4/4/4/4/0. Dark 1x fell from 30/30/30/36/22 to zero. Neither 2x series
changed. This isolates a dependence on paint history but does not
identify a particular browser raster operation. Keep the 15 failures
from the original uninterrupted sequence.

### Unified replay on CLI693 and Ruvis 8a71a31

The run indexed as index696 produced parity-replay-g3c7fxlx. The ten
comparisons completed with 132 case records. Checking their full key sets
and CLI hashes reproduced the table above exactly, including the individual
failed assertions. Removing one case from each report in memory was detected
in all ten checks. The total was 91 visual checks and 20 SpinButton checks.
The 500 PNGs outside SpinButton matched the prior runs byte for byte,
including difference images. All 52 ordinary SpinButton PNGs differed only
within the button icon column, at device x 238 through 248 at 1x and
477 through 496 at 2x. No new crop failed. The hold run records state
and request history without screenshots.

### Gallery drawer return path

Run `node gallery_drawer.cjs` in tools/reference. The end drawer has
two following commands in the source, Back to cards and View notifications.
For both programmatic click and keyboard activation, focus starts on Close,
moves to Save on Tab, clears on Escape, then reaches View notifications
on Tab and Back to cards on Shift+Tab. This uses the default OverlayDrawer
without an explicit focus restoration target.

The earlier 916-step Gallery replay stopped at step 579 on CLI693 in
each profile. Its first 128 screenshots matched the older run byte for
byte. The old expectation skipped the last command after the portal
closed. The 918-step scenario adds the last-command assertion and
Shift+Tab before the original Back to cards assertion. The previous
steps and all screenshots remain required.

### Fractional popover motion

With CLI693 and isolated Ruvis eaf08e0, prfj3Z passed 416 steps across
the four profiles and both motion settings. The 12 earlier failures
were all at fractional positions. Geometry error was zero and the
flat sample differed by at most one. The maximum crop channel difference
was 43. All 96 PNGs and the report matched an independent run. Relative
to 8a71a31, 60 images were unchanged, including all reduced-motion
samples. In dark 1x the total count of pixels over eight increased by
26 across the motion frames, still inside the original per-frame limit.
Use the raw reports to evaluate residuals.

The companion Menu run on 99pDUn exercised 408 steps. Its report and
all 96 images were byte-identical between the two renderer revisions.

### Dialog animation outside the tracked ten

The public RDialog failed the first normal-motion exit check at step 23
on both 8a71a31 and eaf08e0. It removed the panel before the sampler
could check Cancel. This blocks the rest of that comparison. The failure
is separate from the ten scenarios in the unified replay.

An isolated port of the earlier closing state and CSS keyframes to the
current template retained the optional trigger, alert mode and tab origin.
Against 8C8qCU this ran 344 steps on CLI693 and eaf08e0. The 24 reduced
motion frames passed. The same 36 intermediate normal-motion crops still
failed, with exact enclosing edges and flat errors of at most one.
Keep this candidate separate from the public implementation.

Run `node dialog_motion.cjs --layers` and
`node dialog_motion.cjs --layers-reverse` in tools/reference to seek
only the five entrance timestamps in each direction. Both diagnostics
write to separate directories. Forward sampling reproduced all 20 PNGs
byte for byte. The reverse samples differed by at most one channel level.
At 125 ms Chromium reported a 792 by 346 layer with ActiveScaleAnimation
and ActiveOpacityAnimation. The paint count alone cannot establish at
which scale the browser rasterized its contents.

On CLI693 and Ruvis 8a71a31 the updated Gallery run gallery-47uc_l7_
passed 918 steps in each of the four profiles. All 220 PNGs matched
gallery-50npdrwx byte for byte. Removing the two new steps and normalizing
output directory names reproduced every earlier action in order. The
workspace test run passed 13 tests. Strict Clippy covered 65 packages.

### Unified replay after the fractional translation fix

The formal CLI693 and Ruvis eaf08e0 run parity-replay-ocm7ykg0 reused
index696 without recapturing the browser. All 132 case keys were present.
Of the ten tracked scenarios, nine retain failures, totaling 79 visual
checks and 20 SpinButton behavior checks. Their nine reports and 456 PNGs
matched the 8a71a31 replay exactly. Popover motion passed all 416 steps.
Its formal report and 96 PNGs also matched the isolated candidate.
The aggregate command still exits 1. There were no incomplete comparisons
within this set. Separate checks such as Dialog animation are excluded.

### Dialog scaling retest in isolation

With the same animated component, changing only Ruvis from eaf08e0 to
307d346 cleared all 36 intermediate failures. The renderer samples text at
the physical size of a shrinking animated layer under eligible clips.
Two independent 344-step runs on 8C8qCU produced the same report and all
84 PNGs matched each other. A peak channel error of 109 against Chromium
remained within the area thresholds. The regular, alert, title action,
long content, split, fluid and resize comparisons passed 352 frames in
total. The eight reduced-motion control paths passed all 525 steps.

### Formal Dialog animation on CLI693

Ruvis d7e218e adds regression coverage to the 307d346 implementation.
RDialog now keeps the surface and backdrop mounted through exit, with
250 ms normal and 1 ms reduced durations. Changing the controlled open
value back to true during exit keeps the same modal open. The normal
and reduced comparison against 8C8qCU passed all 344 steps. The report
and 84 PNGs matched dialog-motion-kmjaslw9 exactly. The earlier failure
at step 23 is resolved.

The independent interruption fixture requests a reopen after 100 ms.
Require the dialog to retain focus at the original deadline, then close
it again and assert focus inside at 249 ms and on the opening button at
250 ms. Verify another complete cycle and the exact event log. The
27-step scenario is examples/dialogs/interrupt.json. Run it with normal
motion. The Gallery now waits for entry to settle before taking its
screenshot and verifies both sides of the exit deadline after Escape
and after the primary action.

On CLI693 and d7e218e the public control suite passed 525 steps. The
regular, reduced and interrupt paths passed 344 and 27 steps respectively.
Gallery gallery-sq3_07y0 passed 926 steps in each profile. All 220 images
matched gallery-47uc_l7_ byte for byte. The ten indexed reports from
parity-replay-13_waaw4 and 552 PNGs matched parity-replay-ocm7ykg0.
No failures were added to the 99 outstanding checks by the dialog work.

### SpinButton editing and pointer continuity

Run `node spin_edit.cjs` and `node spin_pointer.cjs` from tools/reference.
Use the two output directories separately. The editor recording reads the
reflected attribute and IDL property, input text, focus and the Chromium
accessibility tree. The accessible text is a projected value. Actual
screen reader speech is outside this test.

Require the editor comparison to match all six fields at 17 checkpoints
in each theme and scale. Preserve invalid input as a string in the raw
attribute, with a missing raw number if parsing fails. Compare the AX
number and text independently. Editing 9 and pressing Escape leaves
the displayed 2, attribute 9, AX number 5 and AX text 2. The attribute
persists across Tab and Shift+Tab and changes on the next accepted step.
On the older CLI693 host, spin-edit-qxrqq1ra reported 44 numeric differences
plus 204 missing projections. These checks are outside the indexed ten.

The pointer comparison starts a fresh host per sequence and uses real
press and release coordinates. Compare the full request list, focused
label and displayed value after every action. Exercise a reversal, focus
leaving the control, successive key presses, and switches between pointer
and keyboard input. Keep the hold comparison separate.

#### SpinButton boundary and release

Run `node spin_limit.cjs` under `tools/reference` with the pinned React
packages. The independent Chrome clock trace `spin-limit-web-8QqfnZ`
starts the up press at 3. Releasing at 150 ms delivers pointerup and
mouseup, with one request for 4. Holding through the transition to 5 at
300 ms disables the button. Releasing at 600 ms delivers pointerup only.
Six more requests for 5 arrive before moving away at 1200 ms. Mouseleave
stops the timer and the next 500 ms have no requests. This longer probe
is separate from the original 1100 ms comparison.

The two-clock hold checker now reads both actual histories from trees
before and after the final 500 ms quiet period and compares them directly
to Chrome. It retains all 56 inspections and earlier request checks per
configuration. The previous checker asserted literal native histories and
compared those constants with Chrome. Replaying the edited checker on
spin706 retained eight failures. Spin707 cleared the four rejected-parent
differences. The four limit differences remain under the same criteria.

A second clock capture `spin-limit-web-UjIy8L` also covers reversing a
rejected step. Start from 3, press up, hold down for 600 ms, release and
press up again. The first request is 3.25. Returning to 3 does not change
the stored proposal, so the last request is 3.5. Spin707 also emitted 2.75
and 2.5 while holding down. Spin709 preserves the proposal and passes the
13-step reversal check. Its pointer comparison `spin-pointer-ul4i78ti`
passed all 110 steps. `spin-edit-scahvjin` and `spins-cebjp_m6` passed all
four configurations. `spin-hold-4fa558ko` still reports the four limit
differences. These are isolated CLI697 results.

The isolated spin707 release run `spin-hold-4pz_bx2t` reports static-rust.
Its cases and issues equal development run `spin-hold-uc6niipc`, including
the 56 inspections per configuration and the four Limit mismatches.
This predates the separate reversal fix in spin709.

### Independent repaint triggers

In tools/reference, run `node swatches.cjs --sizes --repaint 4 KIND` on
fresh pages with each of fill, radius, outline, layer, self, neighbor,
remote and history. Use `python -B tools/swatch_repaint.py --isolate
REFERENCE NATIVE P1 P2 P3 P4 P5 P6 P7 P8` at the repository root. The
verifier requires all eight kinds in every configuration, the original
geometry and interaction history, stable hashes and matching pre-change
and cover controls within eight levels. The regular size gate is unchanged.

For Mint large after Enter, the 32 comparisons against tnqBYe and
swatch-sizes-amxwjoi0 started at 42/30 pixels above eight on light/dark
1x. Restoring a temporary change to the fill alone, radius alone, outline
alone or layer hint reduced the counts to 4/0. Toggling the target's
outline alone also yielded 4/0. Toggling only the outline of Blue large,
Blue extra-small or the log left 42/30. Light/dark 2x stayed at 9/0.
The result depends on invalidation of the target, with no evidence that
changing the corner radius is required. The normal uninterrupted trace
retains its original 15 differences.

### SpinButton on CLI710 with Ruvis d7e218e

The local CLI710 executable has SHA-256
`8EF1A9C2DD93CDF002733036424575D3D08D111E49112A317BB3741CA238BB09`.
After preparing the library and spins example, the native example
scenario `examples/spins/reversal.json` passed all 13 steps. Run
`tools/spin_edit.py` and `tools/spin_pointer.py` with the CLI, renderer
and corresponding reference directory. The runs `spin-edit-98s8npde`
and `spin-pointer-ms30osrl` passed 156 and 110 steps respectively.
These supplementary tests are separate from the ten indexed comparisons.

### Unified replay on CLI710 and Ruvis d7e218e

Reprepared all 65 workspace members with the adjacent checkouts.
All 64 consumers resolved their generated references against 264 factory
symbols. The workspace test run passed 13 tests and strict Clippy passed
for all workspace targets. Gallery run
`gallery-bb7o6qxw` passed 926 steps in each of four configurations and all
220 PNGs matched `gallery-sq3_07y0` byte for byte.

The same twelve recordings pinned by `index696.json` produced ten
completed comparisons in `parity-replay-j4qndo02/report.json`. All 132
case keys were present. No pending or incomplete entries remained.
The strict runner exited 1 with 83 failed checks, down from 99 in
`parity-replay-13_waaw4`. All 552 PNGs, including difference images,
matched that run byte for byte.

| Comparison | Prior | Current |
| --- | ---: | ---: |
| Image fallback icon | 4 | 4 |
| Avatar group | 1 | 1 |
| Skeleton pulse | 12 | 12 |
| Swatch sizes | 15 | 15 |
| Navigation providers | 24 | 24 |
| Brand teaching popover | 20 | 20 |
| Popover arrows | 3 | 3 |
| SpinButton editing | 12 | 0 |
| SpinButton hold | 8 | 4 |
| Popover motion | 0 | 0 |

The four hold mismatches concern Limit alone. Each configuration passed
56 value inspections and reported [4,3,4,5] instead of the reference
[4,3,4,5,5,5,5,5,5]. The original seven visual issue lists match exactly.
These counts describe the indexed comparisons only.

### SpinButton limit event timing

Run `node spin_limit.cjs` from tools/reference for the controlled clock,
then `python -B tools/spin_limit.py CLI RENDERER REFERENCE` from the
workspace root. The reference argument is the printed directory resolved
from tools/reference. The two sequences each take 15 native steps.
The report reads actual callback histories at the end of the press,
after release at 1200 ms from press start, and 500 ms after mouseleave.
The three readings include the two setup requests. This additional
diagnostic does not replace or change the indexed hold comparison.

| Press | React IWUYqO | Formal 1s4xgpoi | Candidate vcsgnm6t | Candidate 82yrrpcj |
| --- | --- | --- | --- | --- |
| 150 ms | 3/3/3 | 3/3/3 | 3/3/3 | 3/3/3 |
| 600 ms | 5/11/11 | 4/4/4 | 5/5/5 | 5/11/11 |

The first experiment compares each timer request with the value at
press start. The second also ignores mouseup once the step button is
disabled, matching the missing browser mouseup. That second experiment
passed all four original 144-step holds in spin-hold-fghaq21h. It would
continue dispatching repeated updates while the pointer remained over
the disabled step button after release.

For the longer diagnostic run `node spin_limit.cjs --realtime` in
tools/reference. Use native browser timers for this run. The simulated
clock stalled beyond the acceleration range in a separate experiment.
Real Chrome run T3s07S observed 187 requests including setup by about
2200 ms when releasing at 600 ms, and none after mouseleave. Counts
are timing-dependent. The guard verifies continued activity for more
than a second after release and termination on leave. Neither experimental
component was promoted. The four indexed differences remain open.

### Navigation overlap diagnostics

Run `node nav_overlap.cjs` under tools/reference four times, first without
flags and then with `--edges`, `--pixels`, and `--controls`. Pass the four
output directories in that order to `python -B tools/nav_overlap.py
REFERENCE COARSE EDGES PIXELS CONTROLS`. REFERENCE is the original serial
navigation recording. This checks the browser independently of the
unmodified native comparison in tools/nav_providers.py.

Chrome 159.0.8154.113, React 9.75.0, bmXTiH. The captures
`nav-overlap-KjyS18`, `nav-overlap-LxgGt6`, `nav-overlap-1WBLrW` and
`nav-overlap-BInE3j` passed 126 coarse layout samples, 275 adjacent gap
samples, 77 layout and text samples, and 72 control states. The six
unmodified control images matched the original reference pixel for pixel.

For the tested Settings and focused After pair, a Chrome Overlap layer
spanned both rectangles when their enclosing rectangle's area less their
individual areas was at most 10000 times the square of the device scale.
Measurements use CSS pixels and include the two-pixel focus outline.
At width 240 the last merged gap was 71 at 1.5x and 143 at 2x.
In the merged case, Settings retained colored subpixels through the tested
1.49x sample and lost them at 1.5x and 2x. After lost them across all
seven sampled scales. The extra layer seen at low scales cannot alone
identify the color rendering mode.

Canceling only the category rotation via the Web Animations API restored
colored subpixels in all three 2x control states. Canceling only opacity,
hiding the status, and removing the focus decoration individually did
not. Changing z-index to auto restored all three. Zero restored only
the leading button cases. The intervening status retained colored
subpixels whenever visible. This is evidence for the tested arrangement,
not a general rule for every focused or positioned element.

An isolated native control added will-change: transform to the category
chevron wrapper. CLI710 and d7e218e produced the same four 79-step cases,
24 issues and 80 byte-identical images in nav-providers-offekejj as
nav-providers-t328wsid. No bulk font or threshold change was made.

### Native navigation layer transitions

Prepare the library and providers example, then run
`python -B tools/nav_gap.py CLI RENDERER PIXELS`. PIXELS is the
`nav_overlap.cjs --pixels` output. The Gap fixture uses ArrowRight to
move the trailing button without changing focus. At 1x, 1.5x and 2x,
the 35 steps cover the gaps 19, 20, 71, 72, 143, 144 and 143 CSS pixels.
The test checks layout and focus at each point, compares the text color
mode to Chromium at the corresponding adjacent gaps, checks the
unobstructed status and requires identical RGB images on return to 143.
This is a targeted mode diagnostic. The original four-way provider
comparison retains its pixel, geometry, focus and semantic thresholds.

With a transform hint on the category chevron, d7e218e produced seven
mode differences in nav-gap-7kw2oynj. The two experimental renderers
42f37f2 and 1fcd4e9 passed the mode checks in nav-gap-uc2qwyex and
nav-gap-vznv_wrn. Their 21 PNGs matched each other byte for byte. Both
also passed bmXTiH with 504 exact boxes and matching reports and 80 PNGs
(nav-providers-ciomlqko and nav-providers-t8itwpk0). Only the 2x images
for frames 1, 2, 8, 14, 15 and 19 in each theme differed from d7e218e.
On 42f37f2 the additional category, exclusive, controlled expansion,
split and app navigation comparisons passed 1708 steps across 432 PNGs.

The tightened 1fcd4e9 candidate passed all ten navigation modes on CLI710
in `target/rust/nav723/target/rust`. The 3448 steps and 872 images covered
medium, small, controlled, categories, exclusive, locked, split, apps,
drawer and tabbable. The five modes run on both candidates had identical
reports and 432 byte-identical PNGs. The renderer adjusts text eligibility
in simple unclipped branches. The measurements do not establish general
equivalence for arbitrary stacking contexts.

### Rotated popover edge layers

Run `node arrow_layers.cjs` from `tools/reference`, then run
`python -B tools/arrow_layers.py target/rust/arrow-layers-<id>` from the
repository root using the emitted directory. The diagnostic captures
seven variants together on a black background. Each scale must reproduce
the same PNG five times. Each column has a 64-step sweep in 1/64 CSS pixel
increments followed by four sizes at both -45 and 135 degrees. The
`layers.json` rows record the peak and the number of pixels differing
by more than eight grayscale levels for each comparison.

In Chrome 159.0.8154.113 (`arrow-layers-9uKdfS`), the 1 px transparent
border and equal padding differed by up to 102 levels at 1x and 94 at 2x.
A square fill multiplied by a separately measured rounded overflow mask
matched the bordered shape within four levels at both scales. For the
polygon, each edge contributes a factor between zero and one given by
its inward signed distance in physical pixels plus one half, clamped to
that range. Using only the nearest edge left 68 and 31 pixels over eight
at 1x and 2x. Multiplying all three factors left zero and two. The fill
uses a snapped width while the polygon retains its fractional width.
The combined reconstruction peaked at one for the final eight rows at
each scale. The two remaining sweep pixels occurred at 2x with widths
10.78125 and 10.828125. This isolates the browser layers. Native acceptance
still uses the complete TeachingPopover and Popover comparisons.

### Exterior coverage of a rounded overflow clip

Run `node round_coverage.cjs` in `tools/reference`, followed by
`python -B tools/round_coverage.py target/rust/round-coverage-<id>`
from the repository root. Chrome 159.0.8154.113 produced 22 frames with
five identical captures each in `round-coverage-M7Vh4u`. Each frame
covers diameters 4 through 67 CSS pixels at all four integer origin
parities. The diagnostic checks every pixel directly adjacent to the
four sides of each box. Peaks in `coverage.json` follow left, right,
top and bottom order. It does not omit any pixels from Skeleton tests.

For one opaque white child covering the entire clipped box, a useful
predictor is the derivative of the circle equation across an aligned
2 by 2 physical pixel block. A pixel center exactly on a diameter extension
has no measured exterior coverage. The half-open domain extends half a
pixel beyond the nominal box. Scaling a large declared radius in single
precision can leave the radius just below half the side, in which case
there is no measured exterior coverage either. With 10000px this occurs
at 7, 14, 28, 45 and 56 CSS pixels. With 9999px the exceptions move to
27 and 54. With 100px they move to 53 and 59. Neither 999px nor 50%
showed that rounding effect.

Of the 2560 solid cases, 1866 matched exactly, 679 were within one
grayscale level, five differed by two and ten by thirteen. All fifteen
larger errors occurred at 4 or 6 CSS pixels at 1x. At 10000px, direct
fill, split children, an equal-color gradient and opacity 0.999 all
produced zero exterior coverage in both scales. Extending the child
by 3px retained coverage. Insetting only the bottom edge by 1px left
twelve nonzero cases, all at the second origin phase. The model does
not account for every partially covered clip. This browser experiment
does not establish native parity.

### CLI710 and Ruvis 1fcd4e9 joint replay

The local main run regenerated 65 packages. All 64 consumers referenced
current factories across 264 generated symbols. The locked offline workspace
passed 13 tests and strict all-target Clippy. Gallery `gallery-xeg0hzgw`
passed 926 steps in each theme and scale combination. All 220 PNGs matched
`gallery-bb7o6qxw` byte for byte. Formal `nav-gap-u3aaoamj` passed 105
steps and matched the candidate's cases and 21 images. The provider
comparison `nav-providers-c7pvrxns` matched the candidate's cases and
80 images.

On the unchanged `index696.json`, `parity-replay-c4z03d_v` completed all
132 cases across ten tracked groups with no pending or incomplete groups.
Exit 1 records **59 failed checks**, down from 83 in `parity-replay-j4qndo02`.
Navigation dropped from 24 to zero. Its twelve changed PNGs account for
all changes among 552 PNGs. The other nine issue lists matched exactly.
The remaining visual checks cover brand TeachingPopover (20), swatches
(15), skeletons (12), the original missing-image symbol (4), Popover arrows
(3) and AvatarGroup (1). Four further checks track repeated SpinButton
requests at the limit. Ordinary spin editing and menu motion passed.
These are counts of assertions in the tracked replay, not a measure of
completion for the entire catalog.

### Partial raster control for the local-direction group and swatch sizes

To vary only Chromium's partial raster setting, run these commands in
`tools/reference` and keep their diagnostic directories separate from the
ordinary reference directories.

```sh
node avatar_groups.cjs --local-dir --full-raster-probe
node swatches.cjs --sizes --full-raster-probe
```

From the repository root run
`python -B tools/partial_raster.py --group REFERENCE NATIVE PROBE`.
Repeat the three-argument `--group` option in the same command to check
multiple captures. Probes with the same reference and native directories
share the original frame and measurements. The ordinary result determines
the exit code. The positional form still writes the original single
diagnostic to the supplied probe directory.
It verifies the five screenshot hashes for each state, the actions,
geometry, recorded accessibility tree and all other non-image state,
then reproduces every original regional metric from the saved native
screenshots before comparing those same images to the probe.

The normal 710/1fcd4e9 run used ykvHQ1 and 6Q9fe0. The controls
`avatar-full-raster-probe-p1OIiX` and `swatch-full-raster-probe-HpUB08`
enabled `--disable-partial-raster` in Chrome 159. Across 112 frames the
non-image states agreed. One image in each 1x theme changed in AvatarGroup,
and sixteen in each 1x theme changed in SwatchPicker. No 2x images changed.
The full-raster comparison against avatar-groups-zmoz2m8g and
swatch-sizes-fjtc1t63 had zero regions over budget among 696 and 792 regions.
The frozen ordinary captures still have one and fifteen failures. This
experiment localizes the sensitivity to Chrome's partial raster path and
does not substitute a different reference or a different limit.

A repeat with the normal launch settings, `avatar-groups-web-ygVPBu`,
matched all 24 original images and states. `swatch-sizes-web-Mh87dE`
matched all non-image states and 82 of 88 PNGs. Dark 1x frames 8, 9, 11,
13, 15 and 17 differed. Recomputing all 792 regions against the same
native output gave exactly the original fifteen failures, including
the region identifiers and counts. Five stable samples within a single
capture do not imply byte identity between independent runs.

### Swatch damage boundary

Run `node swatch_damage.cjs` in tools/reference, then run
`python -B tools/swatch_damage.py REFERENCE PROBE` at the repository
root. Use the ordinary size reference and the new damage directory.
The experiment moves the history line horizontally without moving the
swatches. The focused control remains Blue extra-small. Pressing Enter
updates the history while the disabled Mint large control at x=96..128
retains its entire markup and geometry. A separate page renders that
control without a border at the same location.

With 6Q9fe0 and swatch-damage-bRfV6C, each theme had seven partial
intersections and five non-intersections or full repaints. For right
edges 102, 106, 110, 114, 118, 122 and 126, the portion left of the
history line's new right edge rounded up matched the borderless control.
The rest matched the previous frame. At 50, 90, 130, 134 and 142 the
entire swatch stayed unchanged. The prediction across all 24 complete
32 by 32 tiles, including the disabled icon, had peak channel error one.
This gives a controlled test for partial raster behavior without changing
the ordinary component or native renderer.

### Shared rotated edge on CLI710 and Ruvis 4a19665

Fluent's createArrowHeightStyles uses an edge of 1.414 times the arrow
height. At this revision the shared CSS stored its used layout length in
units of 1/64 CSS pixel, as did the positioning calculation in RInfoButton.
The 6 and 8 px heights yield 8.46875 and 11.296875 px after truncation.
Offsets retain the original authored half lengths. Neither Taffy layout
nor unrelated CSS lengths were rounded globally.

Audit 1445 supersedes this workaround. The CSS declares the original
8.484 and 11.312 px edges. Ruvis resolves fixed web sizes before box
sizing and Ruvue exposes the used width to Rust. The three anchored
components measure that width before rotation for each placement.

Before the CSS change, edge736 with the new renderer passed all brand
states and retained four pixels above eight in light 1x Popover frame 7.
The previous 8.484 px edge put the tip on the other side of a quarter-pixel
coverage boundary. After the change both arrow directions had peak error
at most five in the frame 7 and 9 tip regions across all four settings.
The renderer change is restricted to solid rotated leaf panels with a
single rounded corner, transparent equal borders and a triangle clip.

The edge741 and edge742 copies used the same shared stylesheet. Original
thresholds passed for Popover arrows bvs9D6, regular iVyWqo, TeachingPopover
TJQR9n and MevdTh, count IJx22Z, InfoButton EuREKy and controlled and initial
TldXLQ. Together those comparisons covered 2336 steps and 348 PNGs.
The unchanged CSS control edge736 also passed Popover motion prfj3Z in
416 steps. That control is separate from the updated-style replay.

### Stationary RTL avatar damage probe

Run `node avatar_damage.cjs` under tools/reference, then pass its output
directory to `python -B tools/avatar_damage.py` from the repository root.
Chrome 159, dark 1×, avatar-damage-KSs6HM retained 30 relative positions
and three states per position, each stable across five captures. The
right-to-left group never moved during a resize. The leftmost 32px avatar
changed in 12 positions. For this fixture the measured repaint boundary
was three pixels left of the minimum old or new x among changing stacks.
When the boundary crossed the avatar interior, the previous pixels on the
left and the partial repaint control on the right reproduced all pixels.
Otherwise the tile stayed unchanged. The unshifted control had 36 pixels
over eight channel levels. This comparison reuses Chrome color samples
to test spatial extent only. It supplies no native pixels or rendering
rule and leaves the original AvatarGroup comparison in force.

The additional updated-style TeachingPopover navigation run
teaching-navigation-ej1vy003 passed all four 55-step cases, maximum
edge error 0.484375 CSS px.

### CLI710 and Ruvis 4a19665 joint replay

All 65 packages were prepared. All 64 generated consumers resolved
against the 264 library factories. The locked offline workspace passed
13 tests and all-targets Clippy with warnings denied. Gallery
gallery-nt244ska passed four 926-step runs. Of 220 PNGs, 212 matched
gallery-xeg0hzgw byte for byte. The changed files were info and teaching
in each configuration, peak channel difference 10 against the old host.

The ten tracked comparisons in index696.json produced
parity-replay-471nykl7. All 132 case keys were present, with no pending
or incomplete groups. Compared with c4z03d_v, 484 of 552 PNGs were
byte-identical. TeachingPopover brand 20 → 0 and Popover arrows 3 → 0
matched the two isolated corrections in all 116 images and case data.
The other eight comparisons retained identical issue lists and images.
The strict replay returned 1 with 36 differences across five groups,
including Image 4, AvatarGroup 1, Skeleton 12, Swatch 15 and SpinButton
hold 4. This count covers the indexed comparisons only.

Independent CLI710 and Ruvis 6f64d07 trial skeletons-_4vo0vn3 passed
100 steps, 36 states at both scales and themes including reduced motion.
All cases, images and difference maps matched skeletons-jdjgvbr0.
AvatarGroup avatar-groups-txvgvfgk and Swatch swatch-sizes-yamk_3m9
retained their 1 and 15 differences and all 112 PNGs from the formal run.
The round clipping experiment covers a transparent circular clip and a
single full opaque fill. The separate Chrome probe still has counterexamples
at diameters 4 and 6 and for inset content.

### CLI710 and Ruvis 6f64d07

The indexed replay parity-replay-wmld2osa completed all 132 case keys,
returning 1 with 24 differences. Skeleton passed all 36 states. Both
case data and 72 PNGs match the isolated skeletons-_4vo0vn3 run.
Of 552 PNGs, 520 match 471nykl7 exactly. Every changed file is a Skeleton
capture or its difference map. The retained counts are 15 Swatch, one
AvatarGroup, four Image and four SpinButton hold. All 13 workspace tests
and locked offline all-targets Clippy passed.

### Broken image resource provenance and sampling

The [Chromium addition](https://github.com/chromium/chromium/commit/7af5892cab02242279407fc554a2067a6448f3e4)
preceded the move into Blink. The decoded RGBA bytes of both original
images match the later [Chromium resources](https://github.com/chromium/chromium/tree/ff3293b421463d090f04f4d942d64af8cfd3b234/content/app/resources)
at 14 by 16 and 28 by 32. The packaged PNGs use the latter revision.
Retain its [license](https://github.com/chromium/chromium/blob/ff3293b421463d090f04f4d942d64af8cfd3b234/LICENSE)
with source and reproduce the notice, conditions and disclaimer in
materials accompanying binary distributions. This resource keeps its
own license.

Run `python -B tools/image_symbol.py REFERENCE PNG_100 PNG_200` with
G44aRi and the two upstream files in density order. It checks source
hashes, the five Chrome captures per failed state and bilinear sampling
within the 16 CSS pixel marker, independently of the native comparator.
The expected maximum difference was one channel level on all four tiles.

CLI755 and prefix755 11b5aec in isolation passed the unmodified images.py
comparison in images-4vb5wa54, four 49-step runs and 156 inspections.
The 24 PNGs and case data match images-ub4b1i3t. All loaded and restored
screenshots match the CLI710 run byte for byte. Only marker pixels
changed in failed states. Against Chrome 15 pixels at 1× and 43 at 2×
differed by one per theme. No native input image comes from a screenshot.

The 6f64d07 Gallery replay gallery-8mnj3ln6 completed four sequences
of 926 steps. Every one of the 220 PNGs matched gallery-nt244ska byte for
byte. For the isolated image trial, avatars-b3jskxjt passed all 260
regions and four 68-step runs against CBPWJa. Both generated consumer
directories contained LICENSE-Chromium.txt with the full upstream license.

### Holding a step button until pointer exit

Use `node spin_limit.cjs --leave-first` under tools/reference, then
`python -B tools/spin_limit.py CLI RENDERER REFERENCE --leave-first`
from the workspace root. The ordinary release-first comparison is unchanged.
The three traces in spin-leave-web-eMdXpH exit the button with the mouse
still pressed, wait 500 ms, release outside, then wait 500 ms more.
The numbers include two setup requests. Chrome recorded 3, 5 and 11 at
150, 600 and 1200 ms. None were sent after exit. The CLI710 baseline
spin-limit-okvx4d9l reported 3, 4 and 4. The independent trial
spin-limit-3dn7u127 matched all three sequences and all nine reads.
When releasing over the disabled button at 600 ms, spin-limit-csna85c4
still stops at five while Chrome reaches eleven by 1200 ms. The four
strict hold failures in spin-hold-mtx9rd20 therefore remain, now
reporting five requests against nine at the 1100 ms check. Normal
editing spins-ovchida4, raw and accessible values spin-edit-0wzmrjoq
and controlled reversal spin-pointer-paj561w8 passed.

RSpinButton now compares successive proposals against the value observed
when pressing. It continues to propose a bound while held and cancels
the timer on release or exit. The 144-step sequences in each of four
profiles returned identical cases and issue lists for development
spin-hold-mtx9rd20 and static spin-hold-max7hm5f. The release difference
above remains visible in both. Five direction and input-method scenarios
in spin-pointer-paj561w8 passed all 110 steps.

Run `python -B tools/spin_cancel.py CLI RENDERER` for four 12-step
native safety checks. Both a host blur and cancellation of a mouse
contact were applied at 150 ms and 600 ms, with a further 2000 ms
observed after each action. The respective histories stayed at three
and five requests. spin-cancel-ipble4im used the existing mouse handlers.
spin-cancel-se640ph4 added document capture during the press and matched
it exactly, including the limit, pointer and ordinary editing controls.
The shipped implementation keeps the existing local listeners.

### SpinButton formatted editing and AX precision

The isolated fmt765 consumer used CLI760, Ruvis 11b5aec and the original
React 9.75.0 package. Run `node spin_units.cjs` in tools/reference and pass
the emitted directory to `python -B tools/spin_units.py CLI RENDERER DIR`
from the workspace. The four profiles of spin-units-web-76c0R9 and
spin-units-ksve4r3_ agreed across 468 steps. Each profile compares three
editors at 22 checkpoints. The parent accepts Weight text, declines Fixed
text and leaves Local uncontrolled. A user can type "7 bags" while the
accessible value text remains "3 kg". Read the visible text from the
editor's selection.display and the declared aria-valuetext from valueText.
Check focus, raw aria-valuenow and the parent's update history separately.

Use matching flags on `node spin_edit.cjs` and
`python -B tools/spin_edit.py CLI RENDERER DIR` for the following probes.

- With `--formatted`, Wfl88F covers unit suffixes, an incomplete exponent,
  fractional input and keyboard steps. The original implementation recorded
  216 differences in spin-edit-r_iit7u1. The finite decimal prefix parser
  left four in spin-edit-d9wdgmi3, all for the accessible numeric value of
  0.2, once per profile. Native reports 0.2 and Chrome reports
  0.20000000298023224.
- With `--ax-decimals`, eO1IrP and spin-edit-eup8hfj6 cover 14 numbers per
  profile. All 56 raw numeric values agreed. Seven per profile differed
  under strict AX comparison. Projecting the bounded native double to
  IEEE 754 binary32 reproduced all 56 Chrome readings. This diagnostic
  preserves the strict failures and leaves native precision unchanged.

These supplemental comparisons are separate from index696. The original
5Ee45P editor, numeric, pointer, leave-first and cancellation checks passed.
The four long-press differences and two release observations remained in
spin-hold-c3wju0q9 and spin-limit-q74f0z0m. The two-package workspace passed
15 Rust tests and strict Clippy.

### CLI760 and Ruvis 11b5aec focused replay

The original ten index696 groups finished in parity-replay-m3o20ylf with
132 cases, 552 PNG files and 20 failed checks. The strict runner returned
1 as expected for a complete run with differences. Compared with
parity-replay-wmld2osa, 544 PNG files matched byte for byte. Only the four
image fallback captures and their four difference images changed. All
24 image files and cases matched images-4vb5wa54. Images went from four
failures to zero. Swatches retained 15 and AvatarGroup retained one.
The remaining four were Limit request histories in spin-hold-c1nlk7jd,
identical to spin-hold-mtx9rd20. Each profile emitted five requests
against nine in Chrome. Ordinary spins, Skeleton, navigation providers,
TeachingPopover, Popover and the motion replay had no failures.

All 64 generated consumers carried the Chromium notice. The workspace
passed 13 tests. gallery-7rhs81bs completed 926 steps per profile, with all
220 captures byte-identical to gallery-8mnj3ln6. This replay predates the
formatted editor change.

### Restoring a frame under normal Chrome raster settings

Under tools/reference run `node avatar_groups.cjs --local-dir --restore-frame 2`
and `node swatches.cjs --sizes --restore-frame 4`. Omit the final index to
intervene at every frame. Each intervention captures five samples before
and after a temporary zero-opacity root and one intervening screenshot.
It checks that the active element retains its identity and that the page
markup returns to its initial state. The same tools/partial_raster.py command
as above verifies hashes, geometry and accessibility against the ordinary
reference, then measures the original native PNGs on both sides of the
intervention. Only the diagnostic uses the extra style.

With CLI760 replay avatar-groups-6g_csxz0 and swatch-sizes-aaubgaj9,
intervening throughout (L1TYEK and rlo9ly) gave zero failing regions even
in the captures taken immediately before each intervention. Intervening
on the first affected frame alone produced different results.

- Avatar OhqUcf, dark 1x, frame 2. Alan Turing went from 28 pixels over
  eight levels to zero, then from zero to 28 against the original reference
  at frame 5. The chrome-to-chrome difference covered 36 pixels inside
  [21,392,51,424) with a maximum of 13. The diagnostic returned 1 because
  the exact return-to-initial-size check failed in both 1x themes.
- Swatch EzwaZJ, frame 4. Mint large went from 42 to four pixels over
  eight levels at light 1x and from 30 to zero at dark 1x. Six regions
  still exceeded the threshold in subsequent frames, three per theme.
- The same intervention changed no pixels at 2x for either fixture.

Capture history affects the next paint. The two diagnostic settings cannot
replace the ordinary reference. The original 16 failures remain recorded.

### Formatted editor workspace and step-button feedback

After the formatted editor landed, CLI760 and Ruvis 11b5aec prepared all
65 packages. The 64 generated consumers passed the factory and license
checks. The locked offline workspace passed 15 tests and strict all-targets
Clippy. spin-units-azi6102a passed four 117-step scenarios.
gallery-ahbuwnoy passed four 926-step runs with all 220 images equal to
gallery-7rhs81bs. parity-replay-3wxa2i91 reproduced the 20 failures,
132 cases and 552 identical PNGs from parity-replay-m3o20ylf.
This workspace run precedes the pointer and keyboard feedback change.

For the feedback probes, run `node spin_feedback.cjs` in tools/reference.
Pass its output directory to `python -B tools/spin_feedback.py CLI RENDERER DIR`.
Use the same optional mode on both commands. Chrome captures each frame
five times. The threshold for each exercised spin root is the original
one percent of pixels over eight channel levels, with four CSS pixels
of margin. The pressed and keyboard scenarios also compare editor values
and focus independently from image differences.

| Mode | React reference | Prior differences | Isolated feedback772 replay | Regions |
|---|---|---:|---|---:|
| Hover, no flag | md0otN | 48 | spin-feedback-bt4fe_2p | 504 |
| `--pressed` | BncuV6 | 40 after the hover change | spin-feedback-_egjhke3 | 672 |
| `--keyboard` | r3ZLJs | 8 after the pointer change | spin-feedback-0urk1fkd | 128 |

The pressed capture uses one raster thread, completes compositor stages
and installs the browser clock before React loads. Each down, up and
move-away state advances 96 ms. The five samples use a stationary clock
after settling so a short press cannot become a hold. The keyboard path
records down and up separately for Arrow, Page, Home and End keys with
bound and read-only controls. All 216 images and 1,304 regions passed.
The earlier keys771 and final feedback772 versions had identical images
and region metrics. The isolated workspace passed 15 tests, strict Clippy,
the original spin suite and all four formatted editor runs.

### Spin editor feedback and nullable input diagnostics (773-781)

On CLI760 and Ruvis 11b5aec the keyboard, press and hover runs
cover
4 x (50 + 104 + 28) steps. The reports ending in uye86w5z, 6fd6tr5b
and 9hd0hmv0 reproduce all 216 images and 1,304 region measurements
from feedback772. The four Gallery runs in gallery-u4pgme31 each completed
926 steps. All 220 PNG files match gallery-ahbuwnoy byte for byte.

The separate nullable input experiment uses min 3 and max 7, a controlled
reset, a rejected update with display text Pending, local state and an
unbounded editor. Run node spin_empty.cjs with and without --pointer from
tools/reference. The references are xlE5pg and 5HJt7I. The independent
spin_ax_text.cjs run fPMWOO checks the editor text, raw attribute and
numeric projection in 80 Chrome states, including blur.

In the isolated empty778 run with CLI760 the keyboard report had 196
differences and the pointer report had 172. In addition to missing
numbers, the accessible text stayed Pending after editing and disabling
the pressed button moved focus to the first field. The empty780 fixture
also records focusin and focusout by element type. With CLI777 the final
focus matched, but one extra button focus and blur affected 24 cumulative
observations. In empty781 on CLI779 and Ruvis 4a736f0 both traces match
the reference focus sequence and final active element. Reports
spin-empty-odk013dh and spin-empty-1e3ke_1p still exit 1 with 188 and
160 numeric differences respectively. Every difference is native null
versus Chrome AX zero when aria-valuenow is absent. This includes bounded
controls where zero is outside the allowed range. Keep these strict
results separate from the ten-group replay.

### Formal replay yho33d9b

The CLI760 and Ruvis 11b5aec workspace completed prepare for 65 packages,
15 tests and strict Clippy. The ten-group replay completed 132 cases with
no missing groups. All 552 PNG files match 3wxa2i91 byte for byte.
The strict exit status remains 1 with 15 swatch, one avatar group and
four spin hold differences. No tolerance or expected result changed.

### Empty editor focus identity (782)

The Rust fixture examples/spins/src/Empty.rv records each focus edge,
the target tag, the owning editor ID and whether the target is disabled.
It uses the editor ID to match the owning React editor's accessible label.
Reset has no owner. The parent receives the events by bubbling. React's
document capture log supplies the expected order. This compares the
targets and sequence, without claiming identical listener phases.

From tools/reference run `node spin_empty.cjs` and
`node spin_empty.cjs --pointer` and keep the two printed paths.
After preparing rufluent and rufluent-spins, from the workspace root run
`python -B tools/spin_empty.py CLI RUVIS KEYBOARD_REFERENCE` and
`python -B tools/spin_empty.py CLI RUVIS POINTER_REFERENCE --pointer`
with absolute paths. RUVIS is the Ruvis crate directory. The output
directory contains the per-profile scenarios, raw trace and report.

The isolated CLI779 and 4a736f0 replay p_qfken6 and uapzjefd completed
412 steps. The four profiles each tested 25 keyboard and 16 pointer
states across four fields. The only failed comparisons were the same
188 and 160 absent accessible numbers. The strict exit status was 1
for both commands.

### Controlled empty editor commits (783)

Run `node spin_empty.cjs --editing` in tools/reference and
`python -B tools/spin_empty.py CLI RUVIS EDIT_REFERENCE --editing`
from the workspace root. Chrome reference 7hXEzY and isolated CLI779
report myzuo9yw on 4a736f0 cover four runs of 43 steps. Enter sent
Amount text 6, Escape discarded 5, blur sent Amount text 4 and Pending
text 7. Local, Free and Amount then requested 4, -0.25 and 3. The trace
distinguishes text and number requests for Amount. All focus observations
and change sequences matched. The strict run exited 1 on 128 additional
missing-number observations. For these three nullable suites combined
the count is 476 observations of the same AX difference across 244
snapshots. This does not change the scope of the ten-group replay.

### Indexed SpinButton supplement

Use a separate index to keep the ten-group replay comparable. Prepare the
library and spin example against the same CLI and renderer. From
tools/reference run these captures in order and keep the printed
recording directories as absolute paths. Supply one directory per line.

```text
node spin_units.cjs
node spin_feedback.cjs
node spin_feedback.cjs --pressed
node spin_feedback.cjs --keyboard
node spin_edit.cjs
node spin_edit.cjs --formatted
node spin_edit.cjs --ax-decimals
node spin_empty.cjs
node spin_empty.cjs --pointer
node spin_empty.cjs --editing
node spin_pointer.cjs
node spin_limit.cjs
node spin_limit.cjs --leave-first
```

From the repository root, use the CLI executable, renderer crate directory
and an array of those thirteen directories in the same order.

```powershell
$index = "target/rust/spin-supplement.json"
python -B tools/parity_replay.py $cli $renderer $index --spin-supplement --recordings @folders
python -B tools/parity_replay.py $cli $renderer $index --spin-supplement
```

The first command creates a new index and runs it. The second reuses it.
The fourteenth check, spin_cancel, uses native blur and pointer cancellation
with no external recording. The editor, feedback, units and empty checks
each require four theme and scale combinations. The pointer check requires
five sequences. Limit release and leave require two and three durations
respectively. Cancellation requires four combinations of event and duration.
Exit 1 retains strict differences including missing AX values and number
precision. Exit 2 marks incomplete comparisons. A changed reference,
missing case or mismatched CLI must be investigated before comparing
totals. Keep the supplemental count separate from spin_hold in the main
replay because a bound release can be observed in both.

The isolated index784 replay cg4uv0ps used CLI779 with 4a736f0.
All 14 groups produced their expected 54 cases. The strict exit was 1.
The 510 failed comparisons comprise 476 missing numbers, 32 AX numbers
whose reference equals the native value after a float32 round trip,
and two histories for the 600 ms bound press. The latter are observations
after release and after moving away. Both native histories stop at five
requests, while the reference has eleven. The leave-before-release and
cancellation checks passed.

All 14 incomplete case sets were rejected in a coverage probe. A separate
index with deliberately invalid hashes for each reference returned 2 in
5g26mn2w, rejecting all 13 affected groups while spin_cancel passed.
The earlier negative run t8u528lz mixed two runtime source directories
and failed to compile spin_cancel. Exclude it from component comparisons.

The follow-up roajb596 adds explicit matrix ID checks for units and
cancellation, native Rust execution checks for cancellation, limit and
pointer, plus a step count and per-step status check for the five pointer
sequences. All 14 child reports match cg4uv0ps field for field.

### Replay completeness

Each case must include at least the observations specified in
tools/parity_replay.py. The required step, frame, region and history
counts follow the frozen action scripts. A case ID alone is insufficient.
The runner verifies the index and pinned recordings again after each
command and records the SHA-256 of each completed child report. These
checks do not change the per-component acceptance thresholds.

The two existing reports yho33d9b and roajb596 passed the observation
checks for 132 and 54 cases respectively. In memory, replacing each
case with null, then independently dropping one observation or one
reported step, yielded 372 rejected cases. The saved reports were
left unchanged.

### Keyboard events during IME preedit

Run `node editing_keys.cjs` from tools/reference. The offline React
9.75.0 fixture uses the Input and Textarea in events.jsx. Chrome CDP
sets preedit text ni, dispatches ArrowRight and commits the character
U+4F60. Ordinary ArrowLeft before and after composition checks both
edges outside the composing state. For the textarea only, its wrapper
prevents default on both composing edges. The form must still receive
both events with defaultPrevented set. The four profiles in iPneM1 each
record twelve deliveries per field, including wrapper and form.

Isolated keys786, CLI783 and Ruvis 4a736f0, completed 64 steps in
editing-keys-tcuhe1bq. All eight field sequences lacked the same four
deliveries for ArrowRight. The other eight per field matched. Both
models, accessible values, display strings, empty selections, focus and
carets matched after commit. Exclude o54t446m for value comparison,
as that probe read selection.text instead of selection.display.
This tests simulated preedit via CDP and native input, without claiming
validation of any operating system IME or candidate window.

The repeat capture d8OBi1 matched iPneM1 byte for byte in all four
profiles. With exactly the same EditingKeys.rv and editing_keys.py
as the corrected control, isolated keys787 on CLI784 and Ruvis b91f695
matched all 96 deliveries across 64 steps. Its report is
editing-keys-nbbqf06t. The only library migration in this copy was
RMenuItem's call to tasks.dispatch_event. This result is specific to
the candidate. The four runs of 70 ordinary event steps and one disabled
control inspection per profile also passed. Compare events-3gc7xp37
against events-web-22fgNc with tools/event_parity.py.

### Formal CLI783 supplemental results

The Rufluent workspace used CLI783
(3C9DCCB7789EE629B15DAF17053FAF0D3244D7863E70A2091DE13159DAC5D56D)
and Ruvis 4a736f0dde0476cc228ae3963137ec2bb3b9a704. All 65 packages
prepared in dependency order. All 64 consumer factories referenced
existing definitions and all 64 Chromium notices matched the pinned
license text.

The spin supplement e01bzvg3 reused index784. All 54 cases and all
issue arrays in the 14 reports equal roajb596. All 216 PNGs are byte
identical. Each child report digest matched and the pinned reference
directories were rechecked. The 510 strict differences remain open.
The empty cases still have matching visible values, active elements,
focus sequences, event histories and AX text. The 476 absent numbers
remain null in native AX. No numerical conversion or timer workaround
was applied to satisfy the comparison.

The same formal pair completed the locked offline workspace tests
(15 passed) and Gallery matrix gallery-myrzc587 (four runs of 926
steps). The 220 image paths and their bytes matched gallery-u4pgme31.
The unchanged native AvatarGroup and swatch output was checked again
against the ordinary recordings and the independent full-raster Chrome
probes p1OIiX and HpUB08. In 696 and 792 regions respectively the
ordinary comparisons retained one and fifteen failures. The full-raster
diagnostic produced zero in both groups. The ordinary results remain
the acceptance criteria.

### CLI783 ten-group replay

The final snsoehbj report on CLI783 and Ruvis 4a736f0 used index696.
There were no incomplete or pending groups. All 132 cases, issue arrays
and 552 image files matched yho33d9b. Child report hashes and both
recording indexes were verified after the run. The command exited 1
for one avatar group, fifteen swatch and four spin hold differences.
The locked offline workspace all-targets Clippy run with warnings
denied passed. The catalog, design audit and typography checks passed
with 260 exports, 64 consumers, 874 native listeners and 216 component
listeners. Mapping 256 React names does not establish behavioral parity.
CLI784 and the IME preview changes were not used in these results.

### Preedit keyboard delivery and isolated event migration

Chrome 159 with Fluent 9.75.0 produced byte-identical UFO90k and cLuqdw
recordings in light and dark at 1x and 2x. Removing the added preedit
observations reproduced every field of iPneM1. The earlier 16-step
two-editor check on CLI783 (tcuhe1bq) missed four deliveries per editor
in each profile. The initial o54t446m probe misread selection text as the
editor value and was excluded.

The 20-step check samples both editors immediately before and after
ArrowRight during composition. The display stays at `ni`, composition
remains active and the field keeps focus. The listener count moves
from four to eight. After commit and ArrowLeft the test compares the
model, display, selected text, caret and all twelve deliveries per field.
Memo cancels the composing key at its wrapper. The form sees that flag.
Preedit cursor offsets are not compared because the renderer reports
the committed-text caret. These are injected IME events.

With Ruvis ime778 b91f695, isolated CLI790 vw01dcuz and CLI784 1u1aanb7
matched all four profiles and each other. CLI790 also passed the prior
22fgNc comparison z5n5k6zs, 17 records and 70 steps per profile.
CLI790 retains the CLI783 event APIs. CLI784 used migrated menu and
announcement code in a separate seven-package workspace. Its original
menu context fd3ljykv and instrumented 9vjk2wv0 each passed four runs
of 64 steps. The second checked both targets, non-bubbling delivery
and non-cancelability. The 26 announcement snapshots, nested menus,
three tree selection scenarios, three tag picker scenarios and combo
box passed. Its locked workspace tests (15) and strict all-targets
Clippy passed. A separate helper-method click ordering discrepancy
excludes that broader migration from this integration.

### Editable combobox composition probe

The new supplemental probe uses an independent document for each key.
From tools/reference run `node combobox_ime.cjs` to capture states and
`node combobox_ime.cjs --detail` for the separate native browser event
trace. From the workspace root run
`python -B tools/combobox_ime.py $cli $renderer $web` with the state
directory. The state captures QQeVuQ, v3vI3a and 2lN7F9 match byte for
byte. The event captures K2D6QR and 25qymZ also match in all four profiles.

To isolate the desktop default action, repeat the state and event checks
with the same browser recordings and separate key-down and key-up actions.

```powershell
python -B tools/combobox_ime.py $cli $renderer $web --key-edges
python -B tools/combobox_ime.py $cli $renderer $keyDetail --detail --key-edges
```

The optional mode uses `keyEdge` during preedit. It does not execute the
desktop Escape default. It checks four editor snapshots per key and keeps
the original exit status rules. In the detailed report, `eventFieldDiffs`
lists each differing field or unmatched row. The Rust probe records editing
events only. The browser's keyboard rows are kept in `browserKeyRowsOnly`.
Run the replacement scenarios separately with `--replace`.

On CLI847 with Ruvis c27f1bf, the ordinary probe retained 12 state
differences for Escape across the four profiles. The separate edges
matched all 16 state cases. All 16 detailed cases still differed. Each
had three differences in `cancelable` across two composition updates and
the end event. Keep both results. This injection does not exercise a
physical input method.

On CLI790 with ime778, qkn7xyq_ kept 56 strict differences over 16
cases. All 64 focus checks passed. For ArrowRight, ArrowDown, Enter and
Escape, each preedit started with a missing input notification for
`ni`. Its absence propagated to three history comparisons per case (48).
The four Escape runs also differed immediately after the key (display)
and after the following commit (expanded). CDP key delivery kept the
preedit active while the native host canceled it. CDP synthetic Escape
is not evidence of platform IME cancellation behavior. These checks
are separate from the ten-group replay and spin supplement.

The browser emitted non-cancelable beforeinput and input with
insertCompositionText for both updates. On the second update the
prior value was ni with selection [0, 2]. The native model must still
avoid an early commit. The enhanced two-editor test liua1wen explicitly
checked all 16 pre-commit values and models on CLI790. An initial
static test invocation paired a 20-step script with the old 16-step
reference and failed on a missing preedit field. The corrected static
run b_8wx6_a against cLuqdw passed all four profiles.

### Replacing selected text with an IME

In tools/reference run `node combobox_ime.cjs --replace`. Add
`--detail` for a separate browser event trace. For the native comparison,
pass `--replace` after the state recording directory to combobox_ime.py.
The two state recordings sX5JUf and 7oUnNL are byte-identical.
All four profiles of hSQKsw had the same DOM event sequence.
The initial text is Bl. At the middle caret, updates n and ni produce
Bnl and Bnil. An empty composition update removes only the composition.
With the last letter selected instead, the same updates produce Bn and
Bni. On cancellation the reference retains B. The last beforeinput has
empty data, the input has null data and compositionend has empty data.

On CLI790, kzdtd5_k completed 16 cases of 11 steps. The original
comparison retained 48 cumulative history differences and four final
display differences on range cancellation (native Bl versus B).
The two commit scenarios matched displayed text at all stages.
Do not combine these counters with the ordinary ten-group replay.

To pin all three IME recordings, supply the editing keys, combobox
keys and replacement directories in that order. Omit --recordings when
replaying the same index.

```powershell
python -B tools/parity_replay.py $cli $renderer $index --ime-supplement --recordings $keys $combo $replace
python -B tools/parity_replay.py $cli $renderer $index --ime-supplement
```

The supplemental checks require all 36 case IDs. Removing each ID
and separately dropping one preedit observation or composition stage
was rejected in all 72 trials. The previous 24 comparison reports
still satisfied their original coverage checks.

### CLI792 composition verification

The formal host pair uses CLI792 (88F4DCD6) and Ruvis b91f695. Its
five Ruvue source changes enable composing key observation and preserve
the previous event APIs. All 65 packages prepared. All 64 consumers
refer to current factories and include the checked Chromium notices.
The original event test 9zg0x9zj matched all 17 reference records in
each 70-step profile. The enhanced two-editor check dop010o_ passed.

The first indexed IME replay 7gp3n9me pinned index794. All 36 cases
finished. The three child digests and recording indexes were verified.
The case data and differences matched the CLI790 reports exactly.
The editing keys report gfabmgxz had zero differences. The combobox
reports x5ibejz8 and 8_zefq82 retained 56 and 52 respectively. The
replay exited 1. Those 108 field differences include cumulative input
histories. They do not represent 108 unique defects.

### Composition event traces

The tracing variant uses a separate Colors consumer. It captures
compositionstart, compositionupdate, compositionend, beforeinput and
input. Each row carries type, input type, data, composing flag,
cancelability, target value and both selection offsets. A missing
field differs from an empty string. Key events have their own
two-editor test. The detailed trace compares the entire ordered list
and counts a differing list once per scenario. It overlaps the state
tests and is not added to their count.

In the isolated detail796 workspace with formal CLI792 and Ruvis
b91f695, utgwfo5z retained 16 differing lists and 1dremams retained
16. The keyboard cases recorded five editing events each against
eight. The two replacement commits recorded ten each and cancellations
eight each against fifteen. Selection reads returned no value on all
224 native callbacks. A first exploratory handler in keys791 had
assumed selection was present and panicked. The measured handler
records missing values instead.

The separate event audit checks the start and end of each session,
cancelability, update and input ordering, input types, composition
flags and payload equality. Its scope follows
[UI Events §3.6.7](https://www.w3.org/TR/uievents/#events-composition-types)
and [Input Events §7](https://www.w3.org/TR/input-events-2/#input-event-order-during-composition).
It does not override the Chrome comparison or validate every field.
Chrome reported cancelable updates and ends, and its deletion input
carried null after an empty update. On CLI792 the audit found 32
keyboard and 64 replacement violations. The isolated CLI794 reports
q4qwrr_k and wzyephau had zero under these rules and still differed
from Chrome in every list. Removing a single composition event or
flipping its cancelable flag was detected in all 608 negative trials.

### Composition cancellation across three editors

`composition_audit.py --batch` verifies the matrix, source identities, scenario
files and raw trace of the shared Composition entry. It reconstructs all
three detailed reports, including the two synthetic key edges. In the
CLI894 recording, 48 paths and 448 steps passed the native order checks.
All 48 paths differed from Chrome. The two key variants share a browser
reference and count separately only inside this matrix.

The [listener probe](../examples/comboboxes/tests/CompositionPrevent.rv)
tries each of five event types with `preventDefault()` and repeats each
sequence without cancellation. A caret and a selection are each tested
with commit and explicit cancellation. The browser runs use Chrome CDP,
Fluent UI React 9.75.0 ComboBox in both themes at 1× and 2×, and plain HTML input
and textarea controls at light 1×. The native matrix uses RCombobox,
RInput and RTextarea. The [commands](development.md) replay the whole
group. The original comparison thresholds still apply.

The [UI Events cancellation rule](https://www.w3.org/TR/uievents/#events-composition-cancel)
requires a matching end when the initial start was canceled.
The native checks also require this renderer to suppress the rejected
edit, preserve the original selection and emit no extra input.
[UI Events](https://www.w3.org/TR/uievents/#events-composition-types)
defines update and end as noncancelable. The separate input checks follow
[Input Events](https://www.w3.org/TR/input-events-2/#input-event-order-during-composition).
Committed tree selection and display offsets during event dispatch are
checked independently.

On CLI894, 24 canceled starts lacked a matching end. In the isolated
CLI901 run on Ruvis 2fa49aa all 24 received one empty end. The other
120 paths had identical steps, events and diagnostics. The candidate
fixture additionally recorded any noncomposing input after the start.
Chrome 159 continued CDP composition after a prevented start. On the
other 120 paths, values and focus matched. Event differences remained
in cancelability, the resulting default-prevention flag and null versus
empty deletion data. All 144 strict event comparisons still differed.
This supplemental matrix does not measure a physical IME or replace
the existing four-key and replacement checks.

### CLI792 workspace and frozen regressions

On b91f695 the locked offline workspace tests passed (15), followed
by strict workspace Clippy for all targets. Gallery ejabkujd passed
four runs of 926 steps. Its 220 PNGs match myrzc587 byte for byte.
This run preceded the isolated type scale experiment.

The ten-group replay 8nt_d8fy completed all 132 cases with 20
differences (15 swatches, one avatar group and four spin holds).
The spin supplement pr4mvyg9 completed 54 cases with 510 differences.
Both exited 1 with no pending or incomplete scenarios. The index and
child report hashes were checked. All cases, issue arrays and 552
plus 216 images matched snsoehbj and e01bzvg3 respectively.

To reproduce the separate event traces, use the browser capture
flags on both sides. The state recordings are not valid inputs for
the detail check.

```powershell
python -B tools/combobox_ime.py $cli $renderer $keyDetail --detail
python -B tools/combobox_ime.py $cli $renderer $replaceDetail --replace --detail
python -B tools/composition_audit.py $keyDetail $keyReport
python -B tools/composition_audit.py $replaceDetail $replaceReport --replace
```

The two detailed comparisons on the formal paths (y4znu9_y and
mekz1h4b) matched the isolated reports in every field. The listener
audit now checks the three composition listener signatures against
CompositionEvent. The new tracing entry is a standalone test consumer
and was added after the workspace run above.

### Controlled input feedback and composition replay

Run `node ime_feedback.cjs` in tools/reference, then run
`python -B tools/ime_feedback.py $cli $renderer $feedback` from the
workspace root. Chrome captures rTAfaZ and 4mCWLu are byte-identical.
Each field starts in a fresh document. Focus it, select all, compose n,
update to ni, commit 你 and press Tab. Compare the visible text and
focus and the input and change events delivered to the parent form.
React callbacks are retained separately. For the Rust model also check
that preedit never writes a value, a rejected request is made only at
commit, and blur does not repeat it.

The separate event index takes the two detailed browser traces and
the feedback recording. Omit --recordings on subsequent replays.

```powershell
python -B tools/parity_replay.py $cli $renderer $index --ime-events --recordings $keyDetail $replaceDetail $feedback
```

CLI792 zvzz0z98 replayed all 44 cases from index801. Removing a case
or shortening a payload or feedback sequence was rejected in all 88
negative checks. Both detail lists differed in all 16 scenarios each.
The feedback check u_cjzuoq retained 56 field differences. The groups
use different counting units and should be read separately.

Isolated CLI798 with composition792 d8276e3 passed 3vj8hsii and the
ordinary ixtlv2si events comparison. State comparisons gdwnuw32 and
ipqm9eg0 retained 16 Escape differences and eight range cancellation
differences. Each detailed comparison (8s1ztq_6, qv7epmh4) still
reported 16 mismatched lists. The narrower composition audits
m42q4kt3 and 6dltxel2 found no native ordering or payload violations.
In vxl1bl_p the two accepting editors matched. Only the controlled
Rejected input had differences (eight display and twelve event
history observations). Chrome immediately restored Base during
composition. Native retained the draft until commit, requested one
update, restored Base and did not repeat the request on Tab.

### Gallery type scale, run 804

CLI792 and b91f695 ran the revised Gallery in type795. Gallery x5qec5o_
completed 944 steps in each of four profiles. Of 220 PNGs, 196 matched
ejabkujd byte for byte. Only type, photo, initials, online, away and
restored changed in each profile. The lower control strips matched
pixel for pixel after shifting the crop down by 26 CSS pixels.

The separate 80-step inspection in type795/target/styles.json used
type-web-Z1wfn8. All 72 sample boxes passed the containment, height
and non-overlap checks. All 216 size, weight and line height comparisons
matched. Mutating each metric separately, moving the last sample off
screen, overlapping its neighbor or removing the last inspection all
failed the corresponding checks. This measures the live Gallery against
the standalone React type metrics. The two pages have different layouts.

### Preedit selection candidate, run 803

The isolated joint803 consumer used CLI801 with d8276e3. The four
profiles passed the 20-step editor test z6wv85dc, 70-step event test
z9jna5zz (17 records each), 107-step standard combobox ce88nsxq and
131-step editing combobox 4uzzuvar. The batch exited 5 because the
following five strict comparisons returned differences.

* zumhjt74 retained 16 Escape fields, including display, expansion and
  history. _u97kv7g retained eight display and history fields on
  rangeCancel. There were no other combobox state differences.
* 2q2s_633 and j7ijrrko each retained 16 mismatched editing event
  sequences. The separate fzpqe1_l and _r9c_vi2 checks found zero native
  violations and 48 and 72 browser deviations from the tested event rules.
* 7wjhp6h1 retained eight displayed values and twelve event histories
  for Rejected. No mismatch involved model updates or request counts.

Each of the six IME reports passed the case and trace coverage checks.
These results are specific to this isolated build.

### MessageBarGroup motion recordings

Run `node message_motion.cjs` in tools/reference. The same Messages app
uses the default exit-only policy or explicitly enables both directions.
Pause animations on the message itself. Interrupt an exit with Retry,
then let the next exit complete before Retry. In Chrome 159 with Fluent
9.75.0, the first Retry kept the same node. The second created a new
node. While exiting, the row below retained y=266. It moved up to 214
on removal. Fade duration was 250 ms, or 1 ms with reduced motion. In
both mode a new row started one row height above its final position.
At 100 ms it had opacity 0.4 and top 192.4. Exit-only restored the row
immediately. These coordinates describe this recording only.

Recordings IoNpbT, ztrN8F and vV0CC3 contain the same 136 PNGs in 16
profiles, with five identical samples per image. The final recording
also retains all row and part rectangles. Compare the identity of each
surviving row and title association. Require the same reentry identity,
order and lifetime, and compare the untrimmed transformed row bounds
after outward physical pixel projection. Use the Message bars gates above
on each row, part, button margin and viewport. Check flat fill and border
samples even during movement.

Independent bar809 used CLI802 and d8276e3. Rescoring cyzy7c0n against
vV0CC3 in rescore810/stats810.json retained all 664 row observations.
Exit-only passed 56 states. Both mode had 18 differences across eight of
80 states, all at 100 ms on add or resume. They include the icon, moving
border and overlap with the previous row. All row geometry matched.
This experiment does not establish a released component result.

### CLI803 composition and model replay

Ruvue CLI803 (SHA256 9F1D55717E83162ACD691E399FDA4E3346B1E2A58E6E98E74E08696D72B7BA39)
with Ruvis d8276e39fe6a0bbe4a122f1d320fefe1d3ee3996 prepared all 65
packages. All 64 generated consumers referenced current factories and
retained the Chromium license. The custom dispatch migration remains
in an isolated build.

Run 805 used the unchanged indexes. The three reports under b1nab6a9
had 36 complete cases. Editor lt63yunw passed, t3vyudxq had 16 Escape
differences and ux3hxruw had eight rangeCancel differences. State
differences fell from 108 to 24. The 44 cases under 1lpdo0fr retained
16 differing event lists in 6memec_h, 16 in 8nq_ohh4, and 20 feedback
fields in 12d5o6ui. The latter previously had 56. Both strict replays
returned 1. All six sets of observations and differences matched
joint803 exactly, with the index, reference and child hashes verified.
The separate p709gyah and mfewtk_f audits counted 0 native and 48
and 72 browser deviations respectively. Independent 9mgbiga8 passed
four 70-step event traces with 17 records per trace.

Spin supplement fxdrqo3e completed 54 cases. All issue arrays, observations
and 216 images matched pr4mvyg9. The 510 checks remain open.

### Integration 805 on CLI803 and Ruvis d8276e3

The locked offline workspace completed 15 tests. Clippy over all workspace
targets with warnings denied passed. Gallery a_i79rz5 completed four
944-step traces. Its 220 images matched x5qec5o_ byte for byte and all
sample bounds in gallery-type-bdka1lwt matched the separate inspection.
The type scale check reported zero differences.

Main replay 0lz2qhty completed 132 cases across ten groups. It returned
1 with 15 swatch, one avatar group and four long-press differences.
All observations, issues and 552 images matched 8nt_d8fy. No case was
pending or incomplete. This run predates the separate MessageBarGroup
motion candidate. The spin and IME supplements use their own indexes
and are excluded from the main total.

### Message bar lifecycle and raster diagnostics

Run `node message_motion.cjs` and `node message_motion_svg.cjs` in
tools/reference. Pass the two output directories in that order to
`python -B tools/message_motion_svg.py MOTION SVG` from the root. This
diagnostic compares the icon alone. For vV0CC3 and u0Tdh7, translating
the path, SVG, bar or separately promoted bar gave zero peak error at
100 ms in all four configurations. A relative layout offset gave
78, 229, 77 and 154 pixels above eight in light 1x, light 2x, dark 1x
and dark 2x respectively. It does not modify the reference or the gate.

The strict comparison is `python -B tools/message_motion.py CLI RU MOTION`.
On the independent bar811 consumer with CLI803 and d8276e3, 182a6syz
matched 1jnun20d across all 136 images, all observations and all 18
failures. Every failure involved the 100 ms resume or add stage with
both directions enabled. The default exit-only path had zero failures.
The tool tests its second variant in the consumer's ignored target tree.

The default Messages keyboard, RTL, title and resize suites stnpxsl0,
lx50ggdl, w83b4hsz and ix3c10ko passed 1,144 steps and 672 inspected
boxes in all. Both motion preferences passed the 16-step lifecycle test.
The two-package consumer passed 15 tests and strict Clippy. The example
retains the slot while exiting. Automatic capture of an already removed
child from an arbitrary slot remains outside this implementation.

### MessageBar outer edge sampling

From `tools/reference` run `node message_phase.cjs`, then from the repository root run
`python -B tools/message_phase.py <printed-folder>` with the folder resolved against
the reference directory. The independent diagnostic uses a black page, 28 by 36 CSS px
boxes, 21 physical pixel offsets, ten paint configurations, two scales and paired
empty and text-bearing boxes. Each capture must have five identical hashes.

Chrome 159 in `message-phase-KmczdO` gave top and trailing red values of 61 and 41
for an empty promoted box with a white 1px border, #666 fill and opacity 0.4 at
0.4 physical px translation. Adding a single x changed them to 38 and 25 at 1×,
37 and 31 at 2×. At phase f, let A be the first row, B the penultimate row
and C the trailing row of the otherwise identical text box without the promotion hint.
The estimates (1 − f) A and f ((1 − f) B + f C) differed by at most one level
across all 84 edge samples. This uses the browser's own ordinary raster as input.
It is a diagnostic for layer sampling only. Component acceptance still uses the
original React captures and the unmodified region and flat-color checks.

### MessageBarGroup integration and additional phase checks

The CLI803 and Ruvis d8276e3 integration prepared 65 packages. The 64 consumers
resolved all 264 factories and carried the verified Chromium notice. The locked
offline workspace tests passed (15 tests in 67 results), as did strict Clippy.
Gallery `gallery-qjr3j79f` passed 946 steps per profile with all 220 PNGs
byte-identical to `gallery-a_i79rz5`. The dismissal check now verifies retention
before advancing 250 ms. The 80-step typography matrix `gallery-type-ori7x7jw`
matched the independent set. Messages passed 16 steps in each motion preference.
Keyboard, RTL, update and resize passed in `messages-fczu6o5u`, `messages-i3gjo65a`,
`messages-byfs6e3e` and `messages-uebpmnk_`. Their 100 images and reports matched
the staged build. The strict animation run `message-motion-w3loq8h7` reproduced
18 differences in 136 states. Rechecking all saved traces after adding the optional
extended timeline gave the same report.

Independent renderer comparisons with CLI803 and the same component sources:

| Ruvis | Capture | Failed checks | Scope of changed pixels against d8276e3 |
| --- | --- | ---: | --- |
| 5a8b4db | bar814, message-motion-xk9esasu | 12 | 8 leading icons, residual peak 3 |
| 71961d1 | bar815, message-motion-9yln52wk | 0 | 8 entering bar regions at 100 ms |

The 200-state Chrome capture `message-motion-web-1G0mhn` includes all 136 original
observations with identical metadata except filenames and identical five-frame
hashes. On 71961d1, `message-motion-q662opxb` failed four dark checks for resume
and add at 200 ms in both scales. The trailing edge accounts for 596 of 598
pixels over eight at 1× and 1190 of 1194 at 2×. These results are additional
to the standard timeline and remain separate from the main parity replay.

For a single-layer control, run `node message_single.cjs` from `tools/reference`
and pass the resulting absolute folder to `python -B tools/message_phase.py`.
The probe removes the promotion hint and takes a fresh frame before each promoted
sample. In `message-single-Ygb8Or` all 80 captures had five identical hashes.
With the background subtracted, (1 − f) A predicted the leading sample. For the
trailing sample, f B below half a physical pixel and f C otherwise gave a peak
error of one level at 1× and two at 2× over 19 non-integer phases. Reusing a
previously promoted layer or batching many boxes can change this result.

### MessageBarGroup independent renderer verification

Using CLI803 with d8276e3 on the extended reference produced 52 failed checks in
`message-motion-n0rknn50`. All four remaining failures on 71961d1 were also
present in that baseline. In an isolated two-package copy, d08e509 passed both
`bar822/target/rust/message-motion-oho64hmx` (136 states, 3,832 regional checks)
and `bar822/target/rust/message-motion-xe25alu5` (200 states, 5,688 checks).
All 136 shared images were byte-identical across timelines. Compared to d8276e3,
only the 32 extended frames entering at 50, 100, 150 or 200 ms changed. All row
identities, phases and times matched the baseline, and projected edges matched
Chrome. Offline still had up to ten pixels over eight levels at 200 ms in dark
2×, with a peak difference of 30. Both reports passed the original limits.
These comparisons do not count as separate defects or as a full workspace run.

In the same renderer candidate, `motion823/target/rust` retains
`drawer-motion-tw6ynhdd` (9juajY, 216 steps) and `dialog-motion-z_jhg9p6`
(8C8qCU, 344 steps). Both passed with eight cases and 84 frames each,
including reduced motion, exit and reopen. These were isolated builds of the
unmodified examples with CLI803 and Ruvis d08e509.

### Replaying the surface motion supplement

Use the same CLI and renderer as the main replay. Capture the four references
in the order below under `tools/reference`, using `message_motion.cjs --extended`,
`drawer_motion.cjs`, `dialog_motion.cjs` and `menus.cjs --switch-motion`.
Use absolute paths to those directories from the workspace root.

```powershell
python -B tools/parity_replay.py $cli $renderer target/rust/motion-index.json --motion-supplement --recordings $messages $drawer $dialog $switches
python -B tools/parity_replay.py $cli $renderer target/rust/motion-index.json --motion-supplement
```

The first command writes a new index and runs it. Keep the index for subsequent
runs. Each recording is hashed before and after its comparison. The four reports
cover 16 message, eight drawer, eight dialog and four switch configurations.
The message comparison includes the extended timeline and checks each part and
button margin. An incomplete report exits 2. Completed comparisons with strict
differences exit 1. The main ten groups retain their own count, including the
Popover animation, and the ordinary MessageBar sample remains a separate subset.

### Local integration on CLI803 and Ruvis d08e509

The 65-package preparation, 15 workspace tests and strict workspace Clippy
completed successfully. All 64 consumers linked generated factory names from
the current library and retained the Chromium notice. Gallery
`gallery-9qgsrmvg` passed 967 steps in each of four profiles. The Project
index keyboard route covers expansion, child navigation, parent return and
Tab reentry while the independently scoped local bookmarks remain expanded.
Each of five deliberately corrupted flat-tree fields failed the new check.
Of 224 images, four show the new flat-tree state, eight update workspace
and bookmark views, and 212 are byte-identical to `gallery-qjr3j79f`.
Typography `gallery-type-yjxwufd1` passed 80 steps.

The two standalone message runs `message-motion-6i__6d0k` and
`message-motion-hmscj79h` passed with all 136 and 200 images and reports
identical to the respective bar822 builds. The independent indexed replay
`parity-replay-w9gqmhra` with index827 passed 36 configurations across four
groups. All 420 images and case metrics matched the independently built
message, drawer, dialog and switch runs.

The original ten-group replay `parity-replay-1fo1vpsw` completed all 132
cases with the same 552 images, observations and 20 failed checks as
`parity-replay-0lz2qhty`. AvatarGroup retained one, SwatchPicker fifteen and
SpinButton hold four. The strict command exited 1. The motion supplement
does not replace these failures.

### TagPicker dismissal by keyboard

Run `node tag_dismiss.cjs` from tools/reference. From the workspace root use
`python -B tools/tag_dismiss.py $cli $renderer $reference`, where the last
argument is the absolute capture folder. The fixture focuses People, walks
left to the intended tag, then presses Delete, Backspace, Enter or Space.
It covers one tag and every position among three tags, with both accepting
and rejecting parents. Chrome runs each case twice on a fresh document.
The comparison checks final focus, selection order, request history and
bubbling key and click order including cancellation of the key events.
The initial native comparison checked only the final focus destination.
The current runner also checks the order of bubbling focus events.

In Chrome 159 with Fluent 9.75.0, `tag-dismiss-4d4i3E` recorded keydown
and keyup alone for Delete and Backspace. Enter produced a click between
them, Space after keyup. Focus moved to the next tag, falling back to
the preceding tag and finally the editor. The original isolated run
`tag829/target/rust/tag-dismiss-native-cfkqkgda` failed 16 event and 16
focus checks. Selection and requests already matched. The patched run
`tag830/target/rust/tag-dismiss-native-f6cd7noe` and the local integration
`tag-dismiss-native-bunh70ia` passed the same 32 cases on CLI803 and d08e509.

#### Focus event order in the dismissal probe

The same command now snapshots the accumulated trace immediately before
the tested key and verifies that the final trace starts with that prefix.
This excludes preparatory arrow navigation. D and U denote keydown and
keyup, X and Y denote their cancelled forms, C denotes click, O denotes
focusout and I denotes focusin. The native listener is on the parent of
the picker. Chrome records at document level. The timeline checks event
kinds and key cancellation. It does not compare individual event targets.

On CLI803 and d08e509, the expanded check against tag-dismiss-4d4i3E
exited 1. The isolated tag-dismiss-native-9w7w1npt and the integrated
tag-dismiss-native-ry_2334u produced identical reports. All 32 prior
focus destinations, selection lists, request histories and key/click
sequences matched the original passing run. All 32 timelines differed.

| Key | Cases | Chrome | Native |
| --- | ---: | --- | --- |
| Delete or Backspace | 16 | OIDU | DUOI |
| Enter | 8 | DOICU | DCOIU |
| Space | 8 | DUOIC | DUCOI |

The six existing TagPicker comparisons completed 1,244 steps across
four profiles per scenario. Their 312 screenshots matched the isolated
run byte for byte. The reports for caret, tags, pointer, button, locked
and editing matched in full. These comparisons do not exercise the new
timeline assertion.

#### Workspace and Gallery after the TagPicker change

CLI803 and Ruvis d08e509 prepared 65 packages. The 64 consumers had
264 current factories and 64 matching Chromium notices. The locked
offline workspace tests passed 15 tests across 67 result blocks. Strict
all-target Clippy passed. See prepare832.log, test832.log and clippy832.log
under target/rust. The additional focus trace lives in the separate
Dismiss.rv test entry. The package entry remains App.rv.

Gallery gallery-w0ivu3xy passed 968 steps in each of four profiles,
including the new focus assertion for Ben after removing Ada. All 224
PNGs matched gallery-9qgsrmvg byte for byte. Gallery typography
gallery-type-3gqgjqgb passed and matched the four cases in type795.
A separate document-level replay of all five event kinds in
tag830/target/rust/tag-dismiss-native-hmh7qgym matched the complete
ry_2334u report, including the 32 timing differences. Moving the
listener to the same level as the browser did not clear them.

### Independent SpinButton range and serialization control

Run `node spin_range.cjs` from tools/reference. From the workspace root
run `python -B tools/spin_range.py CAPTURE SPIN_REPLAY` with that output
folder and the indexed spin supplement replay folder. The script checks
each child report digest and leaves the strict result intact. A replay
with failures still exits 1. This control uses native HTML inputs with
role spinbutton in Chrome. It does not load Fluent or modify Ruvis.

Chrome 159.0.8154.113 in spin-range-arvdTj exposed the same AX values
at both scales and themes, initially and after restoring the attributes
following a write of 5. Seven ranges and sixteen inputs per range made
1,344 observations across the three phases. With bounds 3 and 7 the
absent attribute yielded numeric 0 while empty, whitespace, nonnumeric
and explicit zero strings yielded 3. With bounds -7 and -3 the absent
attribute still yielded 0 and those four strings yielded -3. AX text
remained Pending. This includes absence outside a positive or negative
range. It does not establish that native accessibility clients should
receive an out-of-range zero.

Against parity-replay-fxdrqo3e, 476 strict differences had both a missing
native raw attribute and a missing native number. All 32 observed decimal
differences matched the browser-only control for the same raw input and
the binary32 round trip. Two hold histories remained outside both groups.
All 510 remain reported. Four deliberately altered controls in
range-negative-gj_99cal were rejected, including a binary64 substitution
and substitutions of a bound for an absent value in both directions.

### Independent actions in a TagGroup

Run `node tag_actions.cjs` under tools/reference and pass the resulting
absolute directory to `python -B tools/tag_actions.py $cli $renderer $capture`
from the workspace root. The reference tag-actions-33v9KT used Chrome 159
and Fluent 9.75.0. Each of four profiles repeated 14 keys on two fresh
documents. The runner compares the name, disabled, pressed and focus states
of all seven buttons and the complete request history. It tests keyboard
behavior and accessibility, without making a pixel comparison.

The test keeps tags mounted. Ben has a disabled secondary action and Cleo
has a disabled primary action. Removing Cleo from the end should return
focus to Ben. The old code always skipped two entries in the filtered list
and focused Alpha. Enter then dismissed Alpha instead of selecting Ben.
The old integrated run tag-actions-native-tw30_k8b had 40 button-set and
36 history differences across the four profiles. The new backward search
excludes actions belonging to the active interaction tag by owner identity.
It leaves the forward search unchanged.

The isolated actions839 run tag-actions-native-pehndivt passed all 56
states. The compact, controlled and standard reports tags-vy7pnths,
tags-vj2a9l3j and tags-79e8_8yc passed all four profiles, including
the standard removal scenario, for a total of 2,532 regression steps.

CLI803 on the updated workspace produced tag-actions-native-8ek878v2.
The entire report matched pehndivt. In the independent focus842 workspace,
CLI808 with Ruvis d08e509 produced tag-actions-native-ajdawfz8 and
tag-dismiss-native-jdojlvm1. The former matched all 56 states of the
CLI803 result. The latter fixed all 32 TagPicker timelines with no other
observation changes. CLI808 is a candidate. These checks do not replace
the failing CLI803 focus report.

#### Event targets for a complete key press

The updated Dismiss fixture records the original element ID of each
bubbling event. Before the tested key the runner saves the option and
editor IDs and names. This also resolves targets removed by the action.
The targets are grouped by event kind, preserving repeated occurrences.
The separate timeline comparison still checks order and cancellation.
Run the default command and repeat with `--split` for individual keyDown
and keyUp actions. Both use the same Chrome tag-dismiss-4d4i3E recording.

On CLI803 the integrated default report tag-dismiss-native-blev1hff
retained the 32 timeline differences and exposed 16 additional target
differences. The latter were confined to keyup on Delete and Backspace.
For instance, a press on Drew moved focus to Ben but sent keyup to Drew.
All previously checked fields matched ry_2334u. The diagnostic split run
tag-dismiss-native-0ose0r1n had 32 timing differences and correct targets.
It exercises the same 32 cases and is not added to the default total.

In the CLI808 workspace focus842, tag-dismiss-native-sa6zv06q retained
16 target differences, and the split replay tag-dismiss-native-8y3y16ha
had none. The earlier timeline-only success on CLI808 therefore did not
establish correct routing for an entire key press. Separately, six old
TagPicker runs on CLI808 matched all 312 PNGs and cases of run 832.

### Recounting the saved strict reports

The following local PowerShell example uses the five indexed suites and
the default dismissal comparison. Substitute your own matching indexes
and output folders when replaying. The original reports point to absolute
child paths. Run the check on the machine that generated them.

```powershell
$t = Join-Path $PWD 'target/rust'
python -B tools/parity_totals.py `
  --main $t/index696.json $t/parity-replay-1fo1vpsw `
  --spin $t/index784.json $t/parity-replay-fxdrqo3e `
  --ime $t/index794.json $t/parity-replay-b1nab6a9 `
  --events $t/index801.json $t/parity-replay-1lpdo0fr `
  --motion $t/index827.json $t/parity-replay-w9gqmhra `
  --tags $t/tag-dismiss-4d4i3E $t/tag-dismiss-native-blev1hff
```

The tool reads existing evidence. It verifies index and reference hashes,
child digests, CLI consistency, coverage, counts and comparison exits.
It recomputes dismissal mismatches from the recorded observations.
Exit 1 means verified differences and exit 2 indicates invalid evidence.
Thirteen negative controls were rejected, including a split diagnostic,
a missing suite member, a changed target and an erased issue list.

The example counted 20 + 510 + 24 + 52 + 0 + 48 = 654 failed assertions.
Several suites observe the same behavior. This historical count covers
CLI803 with d08e509 for main and motion and d8276e3 for spin and both IME
suites. The default tag report ran with d08e509. The tag report records
the CLI and capture digest only. This count cannot establish joint
acceptance on a single current checkout.

### TagGroup integration verification

Run 841 prepared 65 packages on CLI803 with Ruvis d08e509. The 64
consumers had 264 current factories and all 64 Chromium notices matched.
Workspace tests passed 15 tests in 67 result blocks. Strict all-target
Clippy passed. Gallery gallery-own2l7dt completed 968 steps in each of
four profiles, including removal and focus transfer to Internal. All
224 screenshots matched gallery-w0ivu3xy byte for byte. Typography
gallery-type-i032dinf matched all four saved cases. Logs are under
target/rust with suffix 841.log. This integration used the normal
package entry points, independently of the Dismiss event diagnostic.

### Complete key press candidate verification

In the isolated focus850 workspace, CLI810 with d08e509 passed the
updated default and split commands against tag-dismiss-4d4i3E. Reports
tag-dismiss-native-l9ond54r and tag-dismiss-native-76frp9fp matched the
corresponding CLI803 reports after replacing only the recorded incorrect
timeline and target fields with their expected values and updating the
CLI digest. The default comparison moved from 48 differences to zero,
and the split comparison from 32 to zero. The TagGroup comparison
tag-actions-native-jaavp_t2 matched all observations from 8ek878v2.

The six earlier TagPicker scenarios also passed on CLI810. All 312
screenshots and complete cases matched the CLI803 run 832. These runs
exercise the candidate's extra focus processing between press and
release. They do not update the historical comparison totals.

### CLI810 cross-component replay

The candidate CLI digest was
`31d00239d9328ce612406a2f082afe0e361bcd8c63d76b3d1fe712cb09df3af7`.
All five replay hosts recorded Ruvis d08e509. Run the recount above
with the same indexes and browser tag capture, substituting these
directories relative to target/rust.

| Suite | Directory | Cases | Failed assertions |
| --- | --- | ---: | ---: |
| Main | gate852/target/rust/parity-replay-__k_ep9s | 132 | 20 |
| Spin | gate852/target/rust/parity-replay-bbkz6_sk | 54 | 510 |
| IME state | ime851/target/rust/parity-replay-n29dvxdy | 36 | 24 |
| IME events | ime851/target/rust/parity-replay-m5v1qi8i | 44 | 52 |
| Motion | gate852/target/rust/parity-replay-sev9b0q6 | 36 | 0 |
| Tag dismissal | focus850/target/rust/tag-dismiss-native-l9ond54r | 32 | 0 |

The recount verified all indexed files and child reports and exited 1
with 606 differences. The five indexed issue arrays were unchanged from
the earlier runs. The 48 resolved checks were all in tag dismissal.
Of 552 main images, six differed by one pixel each in the ordinary spin
reject and retry frames. The changed pixel was at (252,403) on light
and dark 1x and (504,807) on light 2x. The maximum channel change was
four. The affected region metrics changed by one point within the
original threshold. All other main images, the 216 spin supplement
images and 420 motion images matched the previous runs byte for byte.
The split diagnostic was excluded from both counts.

### Opt-in SpinButton AX snapshot comparison

The public `SpinButtonAxValue` adapter consumes two fields of a single
SpinButton snapshot. Read the raw `ariaValueNow` and the native numeric
`accessibleValueNow`, checking that the host provided both keys. A pair
of nulls denotes absence. A present attribute, including an empty string,
requires the host's already range-adjusted finite number. Mismatched
presence is an error. This conversion does not change the component,
the platform accessibility tree, text or model.

Build with `cargo build --locked -p rufluent-spins --example spin_ax`.
Pass the resulting debug/examples/spin_ax executable with `--spin-ax`
to tools/parity_totals.py in addition to the existing suite arguments.
The tool replays every numeric observation from the three empty and
three editing comparisons through the Rust example. It verifies raw
attributes against the pinned browser captures and reconstructs the
strict numeric issue lists before comparing the projected numbers.
Only the original strict results determine success. Invalid evidence or
a failed adapter exits 2.

Pass `--spin-ax-report` together with `--spin-ax <executable>` to export
the complete comparison as JSON in a fresh `target/rust/spin-ax-*` folder.
The command prints the file path. Each entry under `readings` identifies a
comparison group and a position in the original trace. The first two
parts of `where` identify the profile and zero-based state. For an empty
editor the third part identifies the control. The record retains the raw
attribute, native number, both projections and the Chrome reference.
`numericDifferences` counts just the numeric observations. The totals in
`remainingAssertions` also include failures outside those observations.

The CLI810 reports above contained 1,196 numeric observations.
The public example built against the prepared library reproduced 508
strict numeric differences, 32 with only the missing-value default, and
zero with Chrome 159 binary32 serialization. With the other checks
unchanged the corresponding totals were 606, 130 and 98. The adapter
also matched all 1,344 readings in spin-range-arvdTj when supplied with
the respective absent or range-adjusted numbers. Eight negative inputs
covered inconsistent presence, malformed fields, non-finite numbers
and overflow. The original recount still exited 1.

### Out-of-range SpinButton text commits

Run `node spin_bounds.cjs` under tools/reference and pass its output to
`python -B tools/spin_bounds.py $cli $renderer $capture` from the workspace.
The check uses the original spins entry. Each of four profiles records
19 states with five consecutive equal DOM and accessibility samples per
state. Each native case has 104 steps. Compare the editor string, original
aria-valuenow, AX number, AX text, focus and the enabled states of both
buttons on the editable, disabled and read-only controls. Each press lasts
50 ms and leaves the control before release to keep timer behavior separate.

Chrome 159 with Fluent 9.75.0 in spin-bounds-web-KVK8E5 accepted 9 and
-4 on Enter for a range of 0 to 5. Both buttons remained enabled and
either direction returned the editor to the nearest endpoint. The
committed number and text stayed outside the range until that step.
Only the AX number was clamped. Exact endpoints disabled the corresponding
button. Drafting the next value retained the previous button state until
commit.

The independent CLI812 runs under bounds856/target/rust had 64 failures
in spin-bounds-uy5czeg2 and 16 in spin-bounds-ggcib51b after switching the
button checks from inequality to equality. All 16 were numeric AX values
immediately after Enter. The same component with CLI813's declaration
clamping in bounds857/target/rust/spin-bounds-yya5_w9n passed all 416
steps. This is additional coverage outside the five historical indexes.

### Explicit writes during composition in Chrome

Run `node ime_write.cjs` under tools/reference. The plain HTML probe starts
with Base selected in an input or textarea. It records focus, selection in
UTF-16, composition, beforeinput, input and change at each stage. In
ime-write-WGrkfB all ten sequences agreed in four profiles. Restoring
Base during each input yielded n, Baseni and Base followed by the
committed character. Each preedit started a new composition. The final
insertText was outside composition. The editor returned to Base at [4,4]
and blur delivered no change. In all four profiles the input values, focus
and delivery matched the Rejected field in ime-feedback-web-4mCWLu.
Assigning the current display string matched leaving the value alone.
Replacing only the first draft with Q and a supplementary character moved
the selection to offset 3. The next draft ended at 5 and the committed
value at 4. This browser control does not change the Vue model contract.

### Formal CLI812 replay and SpinButton snapshots

The CLI digest was
`e5817acc39f330bdf570a023b3b85bcd886f458ae2216b28ade273f576faa479`.
The renderer was Ruvis d08e509. The five original indexes and references
are unchanged. Each child report's cases and strict issues matched the
CLI810 replay above, as did all 1,188 images. The last row uses the
combined key press.

| Suite | Index or capture | Report below target/rust | Cases | Strict differences |
| --- | --- | --- | ---: | ---: |
| Main | index696.json | parity-replay-8epnm_kc | 132 | 20 |
| Spin | index784.json | parity-replay-23s8rlud | 54 | 510 |
| IME state | index794.json | parity-replay-iigi0e2j | 36 | 24 |
| IME events | index801.json | parity-replay-klgvhizw | 44 | 52 |
| Motion | index827.json | parity-replay-m7k6w95e | 36 | 0 |
| Tag dismissal | tag-dismiss-4d4i3E | tag-dismiss-native-fntwrjx7 | 32 | 0 |

The split tag check also passed 32 cases in
`tag-dismiss-native-__0n03mh`. The four tag action profiles passed in
`tag-actions-native-_yjfowt5`. Both diagnostics are excluded from the total.

The formal recount with the public Rust example replayed 1,196 numeric
readings. The three absent-value groups contributed 188, 160 and 128
differences. Only these 476 changed with `or_zero()`. With `chrome()`,
32 more readings matched after binary32 conversion. The corresponding
historical totals were 606 strict, 130 defaulted and 98 browser-compatible.
The strict command exited 1. These totals only cover the table above.
The bounds, key and value-assignment probes are separate.

For an independent control, pass the example to the range check.

```powershell
python -B tools/spin_range.py $capture $spinReplay --spin-ax $adapter
```

Use the output of `node spin_range.cjs` for the capture and the Spin
directory above for the replay. For spin-range-arvdTj the check verified
all 1,344 initial, modified and restored readings, supplying absent or
range-adjusted values to the example. All browser projections matched.
Eight invalid inputs were rejected. The check still exits 1 while the
Spin replay has strict differences. The two reports are in
`axprobe855/formal.log` and `axprobe855/range867.log` below target/rust.

The workspace prepared 65 packages. All 264 generated view factories and
64 downstream copies of the Chromium notice were verified. The 18 workspace
tests and strict all-target Clippy passed. Gallery ran 968 steps on each
of four profiles in gallery-6b577q0l. Typography passed in gallery-type-smyhrw68.
Of 224 Gallery images, 220 matched gallery-own2l7dt byte for byte. Only
the moving selection indicator differed on the vertical Tabs page. Four
isolated replays in tabs861 matched the new stripe at 0 ms and the old
endpoint at 300 and 400 ms. The independent tab-motion-jsfwpkbr comparison
passed 96 states with a maximum position error of one CSS pixel.

### Separate keyboard and IME trials after CLI812

The following results are from isolated workspaces. They do not change
the formal CLI812 recount. Both trials retained all original thresholds.
The first paired CLI816 with Ruvis a5e2e5c, the second CLI817 with a600e11.

The keyboard capture at spinKeys858/spin-keys-web-SSKnyy covers a local
Quantity and a read-only input. Each of four profiles has 40 document
events and a selection sample after each event. The local step is visible
to a bubbling keydown listener before the editor moves its caret.
Only PageUp and PageDown on the writable control prevent the default.
The local command handler in the second trial used a single match and
assigned the local display string before the event left the control.

Both trials retained four selection differences per profile on the
read-only field after End and before the next ArrowUp. Native reported
[1,1] and Chrome [0,0]. The other readings matched. The second report
was combo873/target/rust/spin-keys-x1aam7yu. Its spin-bounds-de4_b497
report passed the four 104-step comparisons of committed values outside
the range. The only button eligibility change was to check equality
with the bound. The host clamped the accessibility number and kept
the committed string.

The Rejected example in the two isolated workspaces explicitly restored
the fixed value in the parent input listener after recording delivery.
Neither trial changed the ordinary RInput or RTextarea model. Both passed
all 12 feedback cases and the separate 40 write sequences for two editor
types. The write check also compared synchronous reads and the UTF-16
selection after an actual value change. The example rejected each input
in the refusal case and observed a single model request on commit.
The second reports were ime-feedback-675t_t2p and ime-write-native-wu8bj0o4
under combo873/target/rust.

| Original index | CLI816 folder under combo868/target/rust | CLI817 folder under combo873/target/rust | Strict differences in each |
| --- | --- | --- | ---: |
| 784 | parity-replay-ts0yxanq | parity-replay-bl5h6hcw | 510 |
| 794 | parity-replay-7_gel8gq | parity-replay-m3bcrhno | 24 |
| 801 | parity-replay-pmtfg_n3 | parity-replay-muzuejha | 32 |

The first CLI816 events attempt lacked the combobox example package
and exited 2. The table only includes the full replay with the package
prepared. All 134 cases, issue arrays and 216 PNGs matched between the
two trials. Compared with CLI812, the feedback example resolved 20
differences. Spin keyboard feedback moved the caret in 24 images.
The existing button crops and values were unchanged. The three absent
AX groups matched the formal observations and retained 476 strict
differences.

### File view in Gallery

The Notifications page now demonstrates RToolbarRadioGroup,
RToolbarRadioButton and RToolbarToggleButton. The initial run
view855/target/rust/gallery-xhea3gap failed the stationary-button check.
Hiding the 32 px tags let the smaller toolbar move up by 4 px. The
container now reserves the minimum height of a tag. The same check
passed in view855/target/rust/gallery-h_gwk9w7 under CLI812 and d08e509.
All four profiles ran 997 steps. Of 224 screenshots, 216 matched
gallery-6b577q0l byte for byte. The only new pixels were within the
toolbar at [590,561,844,585) on the Messages and Contrast views.

The Gallery source, scenario and checker were copied back and verified
against the passing workspace. The catalog records 200 distinct direct
Gallery references among 260 public views. In a separate formal run,
files872/trace.json retained four 119-step flows starting from Cards and
28 screenshots. The table height changed from 103 to 123 and back to
103 CSS pixels. Show labels kept its x, y, width, height and focus.
The comfortable view was pixel-identical before hiding and after
restoring the remaining tag. For the Messages and Contrast checkpoints,
the file area matched the longer route in all eight captures. The shorter
route differed outside this area in the navigation or theme button on
seven captures. All 18 tests for the three affected packages and their
strict all-target Clippy passed after preparation.

### Reproducing the empty SpinButton comparison

Use `--spin-ax-report` with the adapter on the six CLI812 reports in the
table above. The result in `spin-ax-zqfz8u14/report.json` retained
all 1,196 readings. The missing-value conversion changed 476 readings
and left the other 720 alone, including 80 numeric zeros. The three source
groups had 188, 160 and 128 changes. The exported records agreed with
the earlier independent reading-by-reading reconstruction. Rebuilding
the adapter against CLI819 produced the same numeric comparisons in
the 1,344-reading range test and rejected the same eight invalid inputs.
Three intentionally incorrect reference numbers still failed under
all three comparison modes.

For an additional independent check, capture three SpinButtons whose
minimum is 3 and maximum is 7. All three receive the same display string.
The first starts with a local null, the second has a controlled null and
the last omits the numeric props. The Chromium reference includes both
the DOM and the accessibility tree. Record a fresh reference from
`tools/reference` with `node spin_pending.cjs` and use the directory
printed on the first line. Run from the root after preparing the library
and the spins example.

```powershell
python -B tools/spin_pending.py $cli $renderer $pendingCapture --spin-ax $adapter
```

Each of four profiles has 39 steps and 18 readings. Check the edit, Escape,
Arrow Up, End and Home for each field, including the numeric request
sequence, focus, each button's disabled state, visible text, raw attributes
and accessible values. All comparisons are exact. An absent number counts
as different from zero. The optional adapter only adds numeric diagnostics.
These 72 readings are separate from the historical total.

`spin-pending-web-a5ttvE` and `spinAudit875/spin-pending-web-fUhZif`
matched byte for byte in all four profiles on Chrome 159.0.8154.113 with
Fluent UI 9.75.0. The original CLI812 and d08e509 run in
`base878/target/rust/spin-pending-2ccjz6f3` had 40 differences. Each
profile included four missing display or accessible strings, three
incorrect disabled states, one unclamped number and two absent
numbers. Applying only the adapter could not repair the actual UI.

The CLI818 trace in `combo876/target/rust/spin-pending-ssvc9hw9`
completed. The analysis script then failed because its optional import
shadowed its tree comparator. The corrected offline check is
`recheck.json`. The subsequent CLI819 run in
`combo879/target/rust/spin-pending-e3ktcwpn` reproduced every reading
and issue with the corrected checker. Both used Ruvis a600e11. Eight
strict differences remained, all absent values at initial focus. Both
projections had zero numeric differences. The strict exit status was 1.
Escape restored the local display and accessible text to Pending.
The raw attribute still contained 6 until the next step requested 4.

### Spin keys, value assignment and controlled feedback

These are isolated development runs. The commands below refer to the
CLI818 and CLI819 consumer copies. In particular, the write example and
its checker remain in those copies pending validation of editor writes.

The following checks use independent React 9.75.0 or plain browser
captures on Chrome 159.0.8154.113. From tools/reference run
`node spin_keys.cjs`, `node ime_write.cjs` and `node ime_feedback.cjs`.
The first line of each command names the matching directory. Prepare
the library and the spins and events examples before running from the
workspace root.

```powershell
python -B tools/spin_keys.py $cli $renderer $spinKeys
python -B tools/ime_write.py $cli $renderer $imeWrite
python -B tools/ime_feedback.py $cli $renderer $imeFeedback
```

The first test captures the value, focus, selection and cancellation
seen during document bubbling and after each of 40 key edges per
profile. The second uses the browser's native input and textarea in
five modes, each starting with a new host. It verifies the sequence of
input, composition and change events, UTF-16 offsets, displayed value
and model requests. The third independently checks the two editable
fields and one controlled field in the Fluent form. Both editor tests
also check the identities and displayed text of the other editors.

| Check | CLI818 under combo876/target/rust | CLI819 under combo879/target/rust | Strict differences per run |
| --- | --- | --- | ---: |
| Keyboard | spin-keys-y6514cnb | spin-keys-4jkcido8 | 16 |
| Committed values outside limits | spin-bounds-jfehzikj | spin-bounds-zknium94 | 0 |
| IME writes | ime-write-native-z337decl | ime-write-native-ii1a_gbg | 0 |
| Controlled feedback | ime-feedback-kds7vop5 | ime-feedback-ydu17mqg | 0 |
| Index 784 | parity-replay-u56s21jn | parity-replay-gnjwn1h3 | 510 |
| Index 794 | parity-replay-d24novsj | parity-replay-7n_yiuz9 | 24 |
| Index 801 | parity-replay-6rfgn4v1 | parity-replay-3u5caboa | 32 |

The candidates used Ruvis a600e11. The two keyboard captures
spin-keys-web-APDA7C and spinKeys858/spin-keys-web-SSKnyy agree byte
for byte. All writable cases matched. The 16 failures are four
read-only selection observations per profile at zero-based event
indices 28 to 30. The plain HTML controls in spinAudit875/anchors-tiJv1O
reproduced a difference after Arrow Up or Arrow Down. On a newly
focused read-only editor, End goes to the end. After either vertical
arrow the browser instead kept the selection at zero. The native
editor still moved to the end. The test retains the difference.

The same 134 cases and 216 PNGs matched across the three indexed suites
between these two builds. The feedback comparison is already part of
index 801. The separate keyboard, limits, pending and assignment checks
are outside the historical total. The 20 fewer strict event differences
relative to CLI812 were observed in the parent that explicitly rejected
edits. An event's captured value and a live element read can differ after
that write. The ordinary input and textarea bindings were unchanged.

### Release scope for the number comparison

The local release uses CLI820 (SHA-256
`47DDB0883D742A98FC84AE43372FF361BA8B0EADD95668F6179A5658A4EAC398`)
with Ruvis `a600e11344a00140581489a0de38385b8d26c7b2`. The only
runtime change from CLI812 is the range check in the spin accessibility
number. A declaration and an IDL write now use the same range. An absent
attribute still yields no number. The host carries the four items
tested with CLI813. The later experiments with programmatic writes and
keyboard defaults remain separate. The 20 fewer event differences
reported for those experiments do not count toward this release.
The keyboard and assignment probes above require those later host APIs.

The component now uses the supplied display string until an initially
empty local editor commits its first number. With no explicit empty
state, it still starts at zero. A step button becomes disabled when
the value equals its corresponding bound. The original input and
keyboard handlers remain in place.

The CLI813 consumer check in `ax884/target/rust` recorded the following
independent results on the released renderer.

| Comparison | Directory | Strict differences |
| --- | --- | ---: |
| Three initial values | spin-pending-md_gh02v | 8 |
| Bounds | spin-bounds-9ynbg78v | 0 |
| Editing | spin-edit-r1qhcl8o | 0 |
| Ordinary | spins-26ks3_r3 | 0 |
| Index 784 | parity-replay-bu8kejg0 | 510 |

All four individual comparisons agreed with the CLI819 case and issue
records. All 54 cases and 216 PNGs in the indexed replay matched the
original CLI812 run. The first Cargo workspace attempt missed Gallery's
generated files. After preparing that package alongside the library and
spins, all 18 consumer tests and strict all-target Clippy passed.

Gallery now demonstrates the distinction between zero planned hours
and a pending team size. In the longer CLI818 Gallery check,
`review877/target/rust/gallery-1sql4ek9` recorded 1,012 steps per
profile and 224 screenshots. Only the four Numbers screenshots changed
from gallery-h_gwk9w7. The narrower CLI813 run in `numbers884` repeated
41 steps in each profile. All 28 inspections exposed identical semantics,
including the initial absent number and the value after leaving the
page and returning. All four initial number panels matched. The only
differences in the full frames were in the Numbers navigation button
at [24,348,196,380) CSS pixels. The short route arrived from the initial
page. The longer route visited Radio groups first.

### Formal CLI820 verification

The local CLI820 build (SHA-256
`47ddb0883d742a98fc84ae43372ff361ba8b0eadd95668f6179a5658a4eac398`)
used Ruvis `a600e11344a00140581489a0de38385b8d26c7b2`. Preparation
completed for 65 packages. All references from 64 generated consumers
resolved against 264 library factories. All 64 Chromium notices retained
the license text. The library, spins example and Gallery passed 18 tests
and strict all-target Clippy.

The SpinButton supplement in `parity-replay-frlu7n73` matched the CLI812
case data, issue lists and 216 PNG files across 14 groups and 54 cases.
Strict comparison still exited with status 1. All 1,196 numeric readings
in `ax884/target/formal885.json` matched the previous audit row for row.
The 510 strict differences fell to 34 with `or_zero()` and to 2 with
`chrome()`. Both remaining differences concern the request history
after a 600 ms press at the limit. This replay covered the supplement
only. The earlier 606, 130 and 98 totals cover the full CLI812 batch.

The separate `spin-pending-cshsbt7t` run had eight missing-number
differences in 72 readings. Both projections matched all 72. The four
profiles in `spin-bounds-kdmktcr2` passed strict comparison. The newly
built adapter also matched 1,344 browser observations in the independent
range matrix with `chrome()` and rejected all eight malformed inputs.
These checks do not contribute to the historical totals.

### Release over a step button that has become disabled

Run `node spin_limits.cjs` in tools/reference for the Fluent capture. Run
`node disabled_mouse.cjs` there for the separate HTML control. From the
workspace root pass the first capture's printed folder to the comparison.

```powershell
python -B tools/spin_limits.py $cli $renderer $limits
python -B tools/spin_release.py $cli $renderer
python -B tools/spin_release.py $cli $renderer --release
```

The first comparison covers 64 fresh cases. Use a 3 to 5 range, an
initial value two steps from the tested bound, and both the center of
the chevron and the button edge. Read requests, editor contents, button
bounds and disabled state at each of six checkpoints. Compare newly
observed document capture events once, at their first checkpoint. Each
theme runs at both 1x and 2x. The four files from Chromium 159.0.8154.113
with Fluent 9.75.0 in `hold886/spin-limits-web-FMqfwS` and
`spin-limits-web-iPkFc1` matched byte for byte.

| Action | React requests before and after waiting | Native requests before and after waiting |
| --- | --- | --- |
| Release on the button at 150 ms | 1, 1 | 1, 1 |
| Release on the disabled button at 600 ms | 3, 9 | 3, 3 |
| Leave at 600 ms, release outside | 3, 3 | 3, 3 |
| Leave at 1200 ms, release outside | 9, 9 | 9, 9 |

On CLI820 and Ruvis a600e11, both `spin-limits-u7d5cm_a` and
`release888/target/rust/spin-limits-4wtacm6r` returned 1. The reports
were identical. For the 16 disabled releases, the document observed an
extra native mouseup after pointerup. Chrome continued repeating until
pointer exit. The three later history readings per affected case gave
48 further differences. The other 48 cases matched, including all
six checkpoints. These diagnostics overlap existing limit scenarios
and are separate from the indexed total.

The HTML evidence in `disabled-web-YdIben` and
`hold886/disabled-web-sQNayD` contains identical event lists for each
of 60 cases at two scales. When the disabled button itself was hit,
Chrome delivered pointerup without mouseup. On a descendant path, the
mouse event reached the path and SVG, stopping below the button. Even
a document capture listener could not observe that mouseup. Pointer
capture redirected the effective target. Some focus readings immediately
after disabling varied, so this check covers event paths only.

### Ending a held step without compatibility mouseup

The parent in `examples/spins/src/Release.rv` records pointerup and
stops propagation of mouseup in capture. With the previous component,
step 9 of `examples/spins/release.json` failed. Releasing at 150 ms and
waiting 800 ms produced `+4+5+5+5+5`. The expected history was `+4`.
The trace and the visible history are in `release888/target/before.json`
and `before-tree.json`.

The component now remembers the initiating pointer ID. A matching
pointerup or pointercancel on the step controls cancels the same
timer as mouseup and mouseleave. The 25-step scenario also releases at
both bounds after the active button becomes disabled. Four additional
cases finish or cancel a second contact from a pen or touchscreen while
the mouse is held. The mouse must keep repeating until its own release.

With CLI820 and Ruvis a600e11, the two `tools/spin_release.py` commands
above each passed 20 cases and 308 steps. The development and static
reports are `release888/target/rust/spin-release-grc85dgy` and
`spin-release-pbts79du`. The development run in the main workspace
passed again in `spin-release-mskozijt`. The strict comparison with
the 64 Fluent cases in `spin-limits-v33ckb_y` matched the earlier
report byte for byte, including all differences. The ordinary,
hold, cancellation, limit, leave and pointer cases and their PNGs
matched the preceding runs. The four history differences in
`spin-hold-91wbs4g1` and two in `spin-limit-i8pt6abt` remain visible.

### Playback in the review schedule

Run the Gallery matrix with a prepared library and Gallery. For the
separate clock test use the React capture `carousel-clock-DtcfRX`.

```powershell
python -B tools/gallery.py $cli $renderer --matrix
python -B tools/carousel_clock.py $cli $renderer $clock
```

CLI820 and Ruvis a600e11 passed 1,052 steps in each theme and scale,
with 57 screenshots per profile in `gallery-9upi9ga7`. On each run the
playback button's pressed state went from false to true, stayed true
through the wrap to the first slide, then changed to false, true and
finally false on remount. The button retained focus for the first
five readings. Hovering paused playback for 4,500 ms. After leaving,
3,999 ms kept the same card and one more millisecond advanced it.
After navigating away during playback, returning to the page and
waiting 4,100 ms left the first card selected with playback stopped. The independent
`carousel-clock-native-45mj1m98` report matched all 60 React states.
The four visual cases in `carousel-autoplay-qf3f6_no` passed 31
steps each with zero geometry differences.

Compared with `review877/target/rust/gallery-1sql4ek9`, 200 of the
224 common screenshots were byte-identical. Four new frames show
playback. The schedule, teaching and overflow frames share the
changed instructions. The pointer left at (835, 360) also changes
button hover fills in the two review-note frames and the delivery
frame. In those three frames all changed pixels were within the
button bounds in each theme and scale.

### Rechecking a second pointer and a second mount

```powershell
python -B tools/spin_release.py $cli $renderer --pass-through
python -B tools/gallery_schedule.py $cli $renderer
```

The first command uses the same step controls in `Limits.rv` with
document capture and normal mouseup propagation. Start a mouse hold
at (292, 24), add a pen or touch contact after 150 ms and either finish
it there or first move it to (6, 6). End or cancel each contact
independently. The second contact must leave the history at one request
for 4. After another 450 ms the history must be 4, 5, 5. Releasing or
cancelling the mouse and waiting 800 ms must leave it unchanged.
In `spin-release-qtmxadp0`, all 64 cases passed 736 steps in total.
The default invocation in `spin-release-hqooyyhx` matched all 20
development and static scenario files byte for byte.

An independent copy of `Limits.rv` added pointercancel to the document
listener and recorded pointer IDs before the event names. On light 1x
the 16 traces in `release888/target/contacts891/signals.json` showed
two different IDs. The second contact's terminal event preceded the
mouse's terminal event. Both targeted a descendant of the upper
increment button, even with the second contact outside. Existing
mouseup and mouseleave handlers are still active.

The second command starts playback on the middle card and leaves
after 1,000 ms. A surviving tick from the old session would select
Decisions. On return the new playback button must have a different
element ID and start unpressed. Check the first card and its selected
tab immediately and again 4,100 ms later. Starting again must advance
once at 4,000 ms. The four profiles in `gallery-schedule-77ixna6f`
passed 29 steps each. The longer Gallery run also retained the same
button ID for all five inspections before navigation and acquired a
new one after returning.

### Numeric snapshot audit after the release change

The public example rebuilt against the CLI820-generated library was
run over the saved CLI812 table. The recount in `spin-ax-niug0w0p`
matched every field of `spin-ax-zqfz8u14` apart from the adapter
executable digest. Of the 1,196 paired readings, precisely 476 changed
when only absent values defaulted to zero. For all 476, both native
fields were absent and the Chrome reference was zero. The remaining
32 numeric differences came from binary32 rounding. The strict,
default-only and Chrome-compatible totals remain 606, 130 and 98
for the same historical batch. The command exited 1 as required
by the strict checks.

The independent CLI823 run in `joint889` used the explicit editor
write experiments. Indexes 784, 794 and 801 retained 510, 24 and
32 strict differences respectively, with all 134 cases and 216 images
matching the preceding CLI822 experiment. The 40 write cases and 12
feedback cases matched. The keyboard comparison kept 16 read-only
selection differences. These runs use a different host and component
copy and are excluded from the CLI812 recount.

### Workspace checks for the release and schedule updates

With CLI820 and Ruvis a600e11, the regenerated library, spins and
Gallery resolved all references from the 64 consumer packages against
264 factories. Each generated consumer retained its Chromium license.
The locked offline workspace tests passed 18 tests across 67 test
groups, and strict all-target Clippy passed. See `test890.log` and
`clippy890.log` under `target/rust`. The design audit checked 900
native listeners and 223 component listeners. As a negative control,
substituting MouseEvent for PointerEvent in the release handler in
memory produced diagnostics for both pointerup and pointercancel.

### Inspecting a SpinButton supplement on its own

Run this after building the [Rust numeric adapter](../examples/spins/examples/spin_ax.rs).
Use the original index and a completed SpinButton replay. The CLI accepts
this mode only with the adapter and only for that single index. The default
audit still requires every original suite and the tag removal evidence.

```powershell
$index = Join-Path $t 'index784.json'
$replay = Join-Path $t 'joint896/target/rust/parity-replay-bepon89l'
python -B tools/parity_totals.py --spin-only --spin $index $replay --spin-ax $adapter --spin-ax-report
```

The scoped report carries `scope = spin-supplement`. It counts every
assertion in the supplement, including nonnumeric differences. For each
numeric reading it compares the original raw attribute with the browser,
checks the native number against the unmodified report and runs both Rust
projections. The command exits 1 whenever the original strict count is
nonzero. Missing suites, conflicting scope arguments and incomplete
evidence produce exit 2.

On CLI825 and Ruvis a600e11, the four-package copy in `joint896` returned
510 strict differences in 54 SpinButton cases. The 1,196 numeric readings
in `spin-ax-only-qm8kwoog` matched the corresponding CLI812 rows one for
one. Defaulting only missing numbers resolved 188, 160 and 128 differences
in the three empty-value scenarios. This left 34 assertions in the
supplement. Chrome's binary32 conversion resolved a further 32, leaving
two observations of the same long press. In `spin-limit-9unk4mvg` both
the released and left states showed five native requests and eleven
browser requests at 600 ms. The native timer stopped on pointer release.
No projection changes that behavior.

The original six-group CLI812 report was regenerated in
`spin-ax-zs4z6eqw` and matched `spin-ax-niug0w0p` byte for byte.
A separate scoped run in `spin-ax-only-9pv8fd3j` had exactly the same
numeric rows. Seven invalid or conflicting invocations all returned 2.

### Explicit assignments and multiline models

Use the [write and shared-model commands](development.md#explicit-editor-writes)
after preparing the library and events package. The controlled rejection
fixture restores the parent's string in its bubbling input listener.
A request still reaches the application and the rejected string never
becomes the committed model. In the four CLI825 profiles the 12 feedback
cases against 4mCWLu and 40 assignment cases against WGrkfB had zero
differences. The assignment checks require the exact event order and
payloads, live display, UTF-16 selection, composition state, sibling
display, stable identities, model, focus and request history. The reports
are `joint896/target/rust/ime-feedback-gjs41ttf` and
`joint896/target/rust/ime-write-native-wcmn3qrj`.

The native shared-model regression types A, Enter and B into Memo.
Rejecting an edit in Name must restore AB with a collapsed selection
at offset 2. Memo and the model retain the line break. Writing back
the same normalized display preserves composition. A subsequent
different preedit ends it. The first fixture compared the single-line
value directly with the multiline source and failed both sequences.
The corrected fixture passed eight cases, 140 steps and 36 snapshots
in `joint896/target/rust/ime-shared-auypu8om`. The original failing
traces remain under `cross893`. These checks use the native input
contract and have no separate browser score.

### SpinButton keyboard values

Run the [key value probe](development.md#rspinbutton) with the four
spin-key-values-web-fWYdda profiles. The document listener and the
post-action tree are checked separately. Each profile contains 168
steps and 80 readings, covering a local number, an accepting parent,
a rejecting parent and a numeric model. The check uses live values at
the document listener. It also checks focus, cancellation, selection,
the raw attribute and the observed update channels. Supplied model
bindings are checked independently of emitted requests.

Local steps now publish the changed number and raw attribute together
before the native default moves the caret. A step that leaves the number
unchanged preserves the existing reflected attribute. Page keys suppress
scrolling while ordinary vertical arrows retain their default motion.
The independent CLI825 probes in `keys895/target/rust` went from 300
differences in `spin-key-values-k7ee34qs` to 276 in
`spin-key-values-5bsf_snj`. All 24 corrected fields were raw attributes
during local stepping. The remaining 176 stepping differences concern
the two accepting bindings. The live DOM can still show an old number
and selection before the parent update reaches the editor. The 100
Enter differences include the separate Rust numeric and text requests,
their effect on subsequent values and selection, and rejection timing.
React requested only a display string for the typed draft. The CLI
keeps the different update contracts visible.

The separate SSKnyy probe in `joint896/target/rust/spin-keys-64gzk1nc`
passed every writable check. Its 16 remaining differences concern the
read-only selection after vertical navigation followed by End. Both
probes retain strict exit 1 and are outside the pinned supplement.

### Secondary buttons in split navigation

Prepare the library and `rufluent-nav`. Capture the two independent pages
from `tools/reference` with `node nav-toggle.cjs` and
`node nav-toggle-life.cjs`. Use the two output directories in the
following commands from the workspace root.

```powershell
python -B tools/nav.py $cli $renderer $toggleCapture --split-toggle
python -B tools/nav_toggle_life.py $cli $renderer $lifeCapture
```

The first command retains the geometry, pixel, navigation and focus rules
of the split action fixture. It additionally compares each raw pressed
state with the browser accessibility tree and the native button. A
cancelled click must reach the owner and leave the toggle unchanged.
An accepting binding updates its state. A rejecting binding records the
same request and retains the old state. The four profiles of
nav-split-toggle-web-mKPiR6 cover 164 states. Each browser image was
stable across five captures. The native replay in
`nav900/target/rust/nav-split-toggle-r59swsgj` completed 652 steps with
zero geometry error. Eight original pixel checks failed. On first entry
at frames 31 and 34, Chrome kept the Reports or Calendar pin neutral
while the native renderer showed the hover color. The press and release
frames matched. The failed command exits 1. The original action fixture
TihIN9 passed all 300 steps in `nav-split-6788b3y8` in the same directory.
The independent Bb2PcD toggle regression in
`nav897/target/rust/toggles-bbcwng_z` also passed all four profiles.

The second command uses nav-split-life-web-vD4fCj. It compares focus,
button order, instance lifetimes, checked and current state, and
activation history. Button IDs are numbered by first appearance in each
run so the test checks actual reuse across frames. Unmounting the
toggle leaves the main and command buttons mounted. Changing the
default while the toggle is absent controls the next mount. Changing
it while visible preserves the user's selection. The initial native
fixture retained the previous selection across remounts. This caused
68 button-state and 60 history mismatches in `nav-split-life-1qbeepye`.
Initializing on the transition from absent to present cleared all 128
in `nav-split-life-9vor22z2`. The four profiles cover 348 native steps
and 176 snapshots. Both reports are under `nav900/target/rust`.
This second command compares behavior and has no pixel score.

### Split navigation hover on a stationary pointer

The browser probe in the Ruvis workspace under
`target/hover894` reproduced the first entry at frames 31 and 34.
The revealed secondary button was already the hit target while the
hover color stayed neutral for another 150 ms without input. A new
move at the same coordinates or a press updated the hover state.
Moving a box geometrically under the pointer updated it immediately.

An isolated CLI825 replay against Ruvis 4f7f5d4 in
`target/rust/hover903/target/rust` passed all 652 steps in
`nav-split-toggle-4c55n_h4`. Of 164 images, only frames 31 and 34
in each of the four profiles changed relative to a600e11. The 76
action images and all case records of the other two fixtures matched
the original runs in `nav-split-3zsa80ic` and `nav-split-life-0ip7qajm`.
The experiment has an order dependency when another sibling is disabled
during the same update. The published a600e11 comparison retains the
eight differences above. This experiment is separate from the six
historical comparison groups.

### CLI825 replay and SpinButton numeric outputs

The six comparison groups below reuse the pinned references of the
CLI812 recount. They ran with CLI825
`62bd7e7d19470b572d61ec7d21080d429aa8c8cc3999f968818ed5e526bbef17`
and Ruvis `a600e11344a00140581489a0de38385b8d26c7b2`. All indexes
completed with no missing cases. The tag sequence used one combined
key press. The replay directories are relative to `target/rust`.

| Group | Evidence | Cases | Strict differences |
| --- | --- | ---: | ---: |
| Main 696 | `parity-replay-tm65993c` | 132 | 20 |
| SpinButton 784 | `parity-replay-18rlutle` | 54 | 510 |
| IME 794 | `parity-replay-ltnwq_cq` | 36 | 24 |
| IME events 801 | `parity-replay-s4oibwwj` | 44 | 32 |
| Motion 827 | `parity-replay-efot_p_d` | 36 | 0 |
| Tag removal | `tag-dismiss-native-0hhvwhgi` | 32 | 0 |

The controlled input rejection fix cleared 20 checks in the event
group. Across 1,188 PNG files, 20 SpinButton images and 24 keyboard
feedback images changed at the caret. Both image comparisons kept
identical case scores. All remaining PNG files were byte-identical.

| Scope | Strict | Missing number becomes zero | Chrome 159 numeric output |
| --- | ---: | ---: | ---: |
| CLI812 six groups | 606 | 130 | 98 |
| CLI825 six groups | 586 | 110 | 78 |
| CLI825 SpinButton supplement alone | 510 | 34 | 2 |
| Numeric readings alone | 508 | 32 | 0 |

The last two rows are subsets of the CLI825 total. The report
`spin-ax-xcgo1b98/report.json` and the scoped audit
`spin-ax-only-t4_h7ql9/report.json` contain the same 1,196 readings
as `spin-ax-4bu3d6nw/report.json` from CLI812. The adapter preserved
all 720 present numbers in default-only mode. The 476 missing pairs
matched browser zero after conversion, even for positive minima.
The 32 decimal discrepancies required the additional binary32
conversion. Neither projection changed any raw attribute or test
threshold. Both commands returned 1 because strict differences remain.

The 78 residual checks comprise 16 pixel comparisons (one avatar and
15 swatches), six request histories during a long press, 24 IME
cancellation checks and 32 event comparisons. Two of those histories
come from the same 600 ms interaction in `spin-limit-bxb5lpym`.
The separate keyboard diagnostics and split navigation fixtures above
are outside these pinned indexes.

### Workspace and Gallery verification on CLI825

All 65 packages were prepared. The 64 consumers resolved against 264
factories and each retained its Chromium license. The locked offline
workspace run passed 19 tests in 67 groups with no ignored tests.
All-target Clippy with warnings denied exited 0. See `prepare899.log`,
`test899.log` and `clippy899.log` under `target/rust`. The design
audit covered 260 public exports, 913 native listeners and 230
component listeners. The catalog and text preset checks passed.

The Gallery matrix in `gallery-ltw_c592` passed 1,061 steps in each
of four profiles. All 228 image hashes matched the generated report.
The new checks toggle Pin budget with Space and Enter, click Undo pin,
verify focus and pressed state, and ensure the button stays in place.

The separate Ruvis 3e04f9ab candidate addresses the sibling update
order and the transition to a translation animation. Replaying the same
three split navigation fixtures in `hover904/target/rust` passed
1,300 steps across `nav-split-toggle-guahz37w`, `nav-split-i049u94j`
and `nav-split-life-p908t17u`. All 240 images and the case records
matched the first experiment. The main workspace and six-group
comparison still use a600e11.

### Row identity, text commits and Tab navigation on CLI825

The following checks use CLI825 and Ruvis `3e04f9ab`. The five-package
workspace in `target/rust/joint908` uses the same component and fixture
files as the local main checkout. Its comparison folders below are
relative to `joint908/target/rust`. These new probes are separate from
the six historical groups.

**Row selection.** The multiple-selection example assigns Draft through
`RTableRowIdContextProvider`, overrides it with a nested Research notes
provider and sets an explicit Invoices ID inside the outer provider.
The header has no row ID. Pointer selection, Space, selection cells and
the header checkbox must all use the same row identity. On this fixture
the previous implementation gave 1,622 failed checks in
`grid907/target/rust/datagrid-multiple-kqhimkro`. The revised multiple
selection, single selection and controlled examples passed the original
YSd3Y7, sDOx0v and nJiviJ references. Each ran 428 steps. Across 8,640
boxes the largest edge error was under 0.00522 CSS px. See
`datagrid-multiple-ycmerrj_`, `datagrid-single-8elb4_zz` and
`datagrid-controlled-pe9rnnpm`.

**SpinButton text.** The [development guide](development.md#rspinbutton)
gives the capture and replay commands. Each mode uses the same fWYdda
recording with 320 key observations. Assert the event value, raw
attribute, selection, committed display, binding and requests exactly.
The default path in `spin-key-values-m8uu5bvb` kept all 276 original
differences. Enabling `text-commit` removed 100 Enter differences in
`spin-key-values-pfa_gedd`. The remaining 176 split equally between
Accepted and Model. They concern when a parent-accepted step reaches
the live editor relative to bubbling and default caret movement.
The older unit and general cases passed in `spin-units-7w4gph23` and
`spins-lf__zn7c`.

The independent 7RlLIP capture covers local, accepting, rejecting and
fixed-display editors. Compare every request and its original spelling,
including spaces, units and empty text. Check repeated Enter, direct
blur, Escape, and a step followed by Enter. In `spin-commit-xi4ko09c`,
148 cases ran 1,316 steps with 592 observations. Eight differences
were the caret position after an accepted step. Replacing the entire
selected display with the same `2 kg` failed 12 raw attribute checks
and four request checks. The native editor kept its text revision and
the host did not emit an input event for this replacement.

An independent Ruvue candidate, CLI828b, reproduced the same scripts in
`trial909/target/rust`. Text mode passed all 320 readings in
`spin-key-values-tyeighsm`, the default path retained 100 Enter
differences in `spin-key-values-i4h1hyr5`, and `spin-commit-a515krm0`
retained the 16 same-text differences. These results do not replace
the formal CLI825 scores.

**Swatch focus.** The [Tab example](../examples/swatches/src/Tab.rv)
switches from Tab traversal to arrow navigation and back. Compare
forward and reverse focus, key cancellation, selection, disabled state,
node identity and request history. Check edges within one CSS pixel,
exact swatch centers and at most 1% of each measured region differing
by more than eight channel levels. The 9Ih45A reference includes five
identical captures of each of 176 frames. In `swatch-tab-a86oyn08`,
all 700 steps and 880 measured boxes had matching behavior and geometry.
Eight pixel checks failed. Frame 22 holds the pointer down on the disabled
Mint button. The picker and button crops both count the same changed
pixels in each profile. The browser applies a pressed style and the
native host suppresses the disabled control's hover and active flags.
The original row, grid and media probes passed in `swatches-pataeg8d`,
`swatch-grid-4qdg0925` and `swatch-media-v38w_aii`. The 88 screenshots,
case scores and 15 existing differences in `swatch-sizes-8cajvxat`
matched `swatch-sizes-26w91hua` byte for byte for the images and field
for field for the reports.

### Split navigation on the updated renderer

The formal renderer keeps the previous CSS hover target when a hover
rule enables pointer events on a child under a stationary pointer.
Hit testing already sees the child. A new pointer sample, even at the
same coordinates, updates hover. Moving or resizing the hit box permits
immediate recalculation. On the original mKPiR6 toggle recording the
eight first-entry differences fell to zero. The final runs in
`target/rust` were `nav-split-toggle-n1s4ylg5` (652 steps),
`nav-split-r6kevj2y` (300) and `nav-split-life-xisbydqt` (348).
All three matched the isolated candidate's case results and all 240
screenshots matched byte for byte.

### Grouped SpinButton verification

Run `tools/spin_batch.py` with the profiles in the development guide. The
default template serves the three edit groups, long holds and two release
times. Empty values use a second template. The bounds and mixed contacts
share a third. The fourth tests interception of compatibility mouse events.
Check the six snapshots per bounds case. Require one pointer release at
the release checkpoint and an unchanged request list through the last
quiet period. Keep the React request comparison even when the browser
continues repeating after release.

#### SpinButton request origins

From `tools/reference`, run
`node spin_origin.cjs TIMERS POINTER LIMIT LEAVE` with the same four absolute
reference directories used by `spin_calls.py`. Use the original Chrome version.
The probe adds a passive capture log and associates each React callback with
the browser mousedown object via a WeakMap. It checks all 440 hold checkpoints
under both clocks, and the five release or leave controls. It leaves the JSX
fixture and original evidence unchanged.

From the repository root run
`python -B tools/spin_origin.py CALLS_DIR OBSERVATION_DIR`. The arguments
are the original spin_calls result directory and the directory printed by
the Node command. The check reads all records together, prints JSON, and
returns 1 for retained differences or 2 for invalid evidence. Run
`python -B tools/spin_origin_test.py` for negative controls.

With React Components 9.75.0 and Chrome 159, releasing over the SVG after
the stepper became disabled delivered pointerup without mouseup. In all
four profiles both sides had requested [4, 3, 4, 5, 5] by release. React
then repeated 5 four times during the 500 ms wait, using the original
mousedown. The separate 600 ms hold followed by a 600 ms wait produced
six more requests after release. Its two failed comparisons observe the
same extra requests before and after leaving. Early release and all three
leave-first controls matched. The second clock confirms the four profiles
without adding routes. Preserve all six strict findings across five routes
and require the native timer to stop on release.

The CLI894 development run with Ruvis 2fa49aa covered 178 paths and
3,622 steps in four matrices. The 30 paths from the fixed historical suites
reproduced all 514 differences. The strict numeric count was 508 across
1,196 readings. Of these differences, 476 concerned an absent number
and 32 concerned single precision. The read-only browser projection
matched all readings. The other six differences were request histories.

The additional 148 paths included 64 bounds cases, 64 mixed contacts
and 20 intercepted releases. All native bounds cases stopped repeating
on release. In 16 cases the browser continued until the pointer left.
Those cases contributed 48 request-history and 16 mouse event differences.
These checks share scenarios with the earlier investigation and stay
separate from the historical suite totals.

### Rechecking absent numeric values on Ruvis 3e04f9ab

On CLI825 the entire SpinButton index 784 ran again in
`parity-replay-31ml8uhd`. All 14 entries and 54 cases completed.
The strict replay and the adapter audit both returned 1. Both keep
the original comparison failures. The public Rust example from
`adapter909.log` produced `spin-ax-only-s8ogf7h_/report.json`.
The numeric case records and all 1,196 individual readings agree
with the earlier a600e11 run.

| Numeric fixture | Readings | Both values absent | Strict differences | After or_zero | After chrome |
| --- | ---: | ---: | ---: | ---: | ---: |
| Edit | 68 | 0 | 0 | 0 | 0 |
| Formatted | 96 | 0 | 4 | 4 | 0 |
| Decimal | 56 | 0 | 28 | 28 | 0 |
| Empty | 400 | 188 | 188 | 0 | 0 |
| Empty, pointer | 256 | 160 | 160 | 0 | 0 |
| Empty, editing | 320 | 128 | 128 | 0 | 0 |
| Total | 1,196 | 476 | 508 | 32 | 0 |

`numericByGroup` reports the same counts per fixture. A zero fallback
kept all 720 present numbers unchanged. The full SpinButton supplement
includes two more strict checks, both of the request history for a
600 ms hold. Thus its counts are 510, 34 and 2. The projected values
are read-only. The adapter rejected eight malformed, inconsistent or
out-of-range input lines. A present empty string with a numeric value
of 3 stayed at 3.

`spin-ax-cbrym77t/report.json` uses the rebuilt adapter on the earlier
six-group records. Those counts remain 586, 110 and 78. They describe
the historical scope. The new check on 3e04f9ab replayed the SpinButton
supplement separately. Saved reports include `indexedRendererRevisions`
for the indexed suites. If the revisions differ, `renderer` is null.
The independent tag record has no renderer revision.

Seven packages were prepared for the affected components, consumers
and navigation regression. All 64 generated consumers resolved against
264 factories and their Chromium notices passed the digest check.
The seven packages passed 19 tests in nine result blocks and strict
all-target Clippy. See `prepare909.log`, `test909.log` and
`clippy909.log`. The design audit found 260 exports, 64 consumers,
916 native listeners and 231 component listeners.

### Gallery numeric snapshots and isolated input experiments

The focused Gallery replay `gallery910-proof` ran 108 steps for each
theme and scale. It exercised numeric controls, team size, the palette,
dynamic addition of Gold and the delivery grid. All 24 screenshots
matched the corresponding files in `gallery-ltw_c592` byte for byte.
The shorter diagnostic `gallery909-proof` matched 16 of 24. It omitted
the earlier keyboard and pointer inputs. Adding back Tab, Fields and
Radio groups before Numbers and the two earlier pointer positions
before returning to routing restored the focus ring and row hover.
The comparison retained the two original traces.

For each profile, the seven team-size inspections gave native numbers
`None, 6, 6, 4, 7, 3, 3`. Both read-only projections produced
`0, 6, 6, 4, 7, 3, 3`. Initially the empty attribute pair was absent.
After editing and Escape the display read Pending again, while the
raw attribute and AX number still represented six. These are Gallery
assertions on the fallback contract. The independent browser
comparison remains the 1,196-reading audit above.

Two further experiments used copies of the same Rufluent files with
Ruvis `3e04f9ab`. CLI831 combined the controlled step change and the
same-text replacement change. In `combo910/target/rust`,
`spin-key-values-rrkq0fck` and `spin-commit-f706_nqh` passed all
320 and 592 observations respectively. The default numeric mode kept
100 Enter differences in `spin-key-values-ha8c1xcr`. CLI830b tested
disabled pointer states separately. In `color910/target/rust`,
`swatch-tab-6y_avvg_` passed all 700 steps. Exactly four screenshots
changed, all at frame 22. The original row, grid, media and size
fixtures kept the same 356 images, cases and issues, including the 15
size differences. Neither experiment changes the CLI825 totals.

### Menu dismissal overrides and mixed choices

The original command path closed the menu on Enter even with an explicit
`persist-on-click` value of true. The sequence in
`menu911/target/probes/before.trace.json` shows Copy, then Actions and
`Events C.`. The revised component computes the item's effective policy
from the nearest menu and the item type. A single activation uses the same
policy at each open ancestor. Choosing a value still updates only the
nearest group. Closing a link and canceling navigation are independent.

From `tools/reference` run `node menus.cjs --persist` and
`node menus.cjs --persist-choices`. Use the resulting directories with
`python -B tools/menus.py CLI RU REFERENCE` and the matching flag. The
same stable five captures, four profiles, exact event and focus checks,
one CSS pixel geometry bound and existing regional image limits apply.

| Chrome 159 and Fluent 9.75.0 | Rust capture in menu911 | Steps | Frames | Strict issues |
| --- | --- | ---: | ---: | ---: |
| Commands nuCmWT | menu-persist-bcw0hb2t | 920 | 96 | 0 |
| Mixed choices 5rkgQz | menu-persist-choices-7o6zj91j | 592 | 64 | 14 |
| Nested policy changes bFRICc | nested-menu-persist-1deovz5b | 812 | 72 | 0 |
| Standalone context cFlqaq | menu-context-oxc217q1 | 256 | 60 | 0 |
| Six existing menu suites | target/probes/summary.json | 5,636 | 532 | 0 |

The last three rows include separate regression probes. The nested
probe changes the inner and outer menu defaults in opposite directions.
The two new public views exercise the command and mixed-choice rows.
Across 8,216 steps, all 4,684 boxes had zero edge error. CLI825 used
Ruvis `3e04f9ab`. A separate replay on that pinned revision checked
the five replays affected by the local renderer update. All 300
screenshots and 2,832 steps agreed. The two-package consumer tests
and strict Clippy used `df19aeb`.

Keep the nonzero result for mixed choices. Both 1× profiles have seven
text raster differences each. Both 2× profiles pass. The checked
values, indicator, events, link cancellation, dismissal and focus agree.
The 32 light-theme layer captures in `target/probes/layers-RD1bvu`
match the corresponding Chrome images. They show different overlapping
layers on initial open, reopen and selection. Their bounds alone do
not determine which text uses LCD sampling.

### DataGrid sorting and keyboard focus

Run `node datagrid_sort.cjs` in `tools/reference` once without a flag
and once each with `--initial`, `--locked` and `--accepted`. The script
uses the local Fluent UI React 9.75.0 installation. It checks the
column-header attributes, button and header accessibility names,
keyboard focus, request sequence, DOM row identity and cell text.
Use the printed reference directory with
`python -B tools/datagrids.py CLI RU REFERENCE` followed by the
matching option below. Use the same four profiles, five consecutive
identical browser captures, exact semantic checks, one CSS pixel
edge limit and 1% budget for differences above eight per RGB channel
in each DataGrid region and the entire viewport.

| Option | Chrome 159 capture | Native run in grid912 | Behavior |
| --- | --- | --- | --- |
| `--sort` | HEPUPp | a319g6he | File toggles and Owner starts ascending |
| `--sort-initial` | gGLlUy | _oxn9622 | Owner starts descending |
| `--sort-locked` | EWLoKm | 7vxhguqp | File stays ascending through all five requests |
| `--sort-accepted` | P1AMT6 | bdxetav1 | Parent accepts both updates and two equal owners retain source order |

The first three fixtures have identical ascending order for File
and Owner. The fourth makes these orders distinct and exercises
a tie after a different sort. It starts with a controlled direction
and no column. Owner ascending produces Research notes, Invoices,
Draft. Arrow Down from Modified focuses Monday. Modified has no
sort attribute and issues no requests. The other two headers
keep the column role and focus their nested buttons.

The initial compiler rejected `aria-sort` on a div with an explicit
columnheader role. CLI832 and Ruvis `df19aeb` passed all four runs,
1,776 steps, 448 frames and 9,408 boxes with zero edge error.
The audit in `sortref911/audit912.json` found no pixels above eight
in any grid, including the arrow or a four-pixel focus margin.
The largest full-frame discrepancy was 96 pixels in the request
history at 2×. The strict comparison passed without changing any
limits. The request text can rasterize differently at the end of
a run.

The earlier grid911 run also checked FW861p, VGpAWm, YSd3Y7, sDOx0v
and nJiviJ on the unsorted path. All 2,140 steps passed with maximum
edge error 0.010422 CSS pixels. The shared Table arrow paths and CSS
retained the `QrC0lk` result across 916 steps and 724 box checks.
`node table_assets.cjs` checks both components against version
2.0.344 of the icon package and the bundled MIT license.

### Local CLI833 integration and Gallery

The local CLI833 digest is
`C9046F256433B00681AA069A12E7E058E04321DBF1E5268669C4098DCEFB2B6C`,
paired with Ruvis `df19aebaf7a6c0ebd8bf2edf22e0c256851e48f4`.
The renderer workspace passed 769 tests with 54 ignored and strict
Clippy. The CLI833 development host matched all 74 steps from the
CLI832 development and static hosts. A div column header needs
`grid-aria-sort=1` to set any sort token, including explicit `none`.
On the older renderer the same fixture worked until its first such
assignment. An absent sort attribute and the original table headers
worked on both revisions.

The library, DataGrid, Table, Providers, Menus, SpinButton and Gallery
packages were prepared again. Their 19 tests and strict all-targets
Clippy passed. All 64 generated consumers referenced available factories
from the set of 264. All 64 generated Chromium notices passed the digest
check. The three targeted replays matched the candidate case records and
issue lists. All 272 screenshots were byte-identical. See
`target/rust/receipts915.json` for the report hashes.

| Replay under `target/rust` | Steps per profile | Frames | Strict differences |
| --- | ---: | ---: | ---: |
| `datagrid-sort-accepted-9ypk6ab9` | 111 | 112 | 0 |
| `menu-persist-_hqpam3z` | 230 | 96 | 0 |
| `menu-persist-choices-97tfm4nb` | 148 | 64 | 14 |

The mixed menu retains seven text rasterization differences per theme
at 1×. The 2× profiles passed. The comparison limits are unchanged.

The focused Gallery replay in `target/rust/gallery915-proof` covered
135 steps in each light and dark profile at 1× and 2×. Sorting by Team
moved the selected Release row to the first position. Deselecting and
reselecting it there worked, and descending order moved it to the last
position. The header reported `none`, `ascending` and `descending` while
its internal button owned focus. All 32 screenshots matched the staged
run. Five unchanged screens per profile also matched the previous Gallery
reference. This replay covered the affected paths only.

The rebuilt Rust adapter rescored the frozen CLI825 and Ruvis 3e04f9ab
SpinButton supplement. `target/rust/spin-ax-only-gf7zuiia/report.json`
matches the earlier report except for the adapter digest. Of 1,196
unique readings, exactly 476 had both fields absent. The zero fallback
preserved all 720 present numbers, with 32 precision differences left.
The Chrome 159 projection matched every numeric reading. The two hold
history differences remain. These are results on saved observations.
The strict report and exit status are preserved.

### Combobox text replacement on CLI833 and an isolated host

Run `node combobox_replacement.cjs` in `tools/reference`. To record a
second reference with a fixed children array, add `--stable-children`.
From the workspace root run
`python -B tools/combobox_replacement.py $cli $renderer $reference`
for each output directory. The two recordings use identical actions.
They differ in whether the React parent creates a fresh array of option
elements on each render. The default run uses a fresh array.

The new fixture covers 37 cases at 1× and 2× in both themes. Each run
has 3,908 steps and 1,292 observed states. The 32 screenshots each have
five identical browser samples. Position and size use the 1 CSS pixel
edge limit. The shell, editor, listbox and visible option regions use
the existing per-channel limit of 8, both with and without a 4 CSS pixel
margin. More than 1% of pixels over the limit fails a region. Controls
and the current option are checked separately from visible options and
mounted DOM options. Preedit selection comes from the editor's live Web
API. The event log covers the component and its surrounding container.
The browser's extra document listener is diagnostic only.

Both runs used Ruvis `df19aeb`. The CLI833 run uses the original
component `417fd30c`. The candidate pairs CLI840 with the isolated
component `24e0a0ec`. It keeps the closed list hidden while the editor
has focus, distinguishes text insertion from a printable key and
checks refused selection changes after parent rendering. The host
also changed input and change delivery and attribute reads. These
results measure the combined changes.

| Profile set | Cases with no differences | Strict differences |
| --- | ---: | ---: |
| CLI833, fresh arrays | 0 / 148 | 1,844 |
| CLI840 candidate, fresh arrays | 144 / 148 | 8 |
| Same candidate trace, fixed array | 140 / 148 | 88 |

The fresh-array recording `combo-replacement-web-nzWAaT` matched
the earlier reference on all states and screenshots. In the original
`combo-replacement-1ha6_pa8` report, 976 assertions concern reading
options from the DOM. The candidate
`combo917/target/rust/combo-replacement-8h9s1t8h` matched all 5,784
box positions and all measured image regions. Each profile still
reports two observations at the same step of `space-changed`. During
preedit of x, the browser restores Amber and the candidate clears
the active option. Both return to Blue after commit.

The fixed-array reference under
`combo917/target/rust/combo-replacement-web-fK2L72` was also scored
against those saved native steps. It keeps the active option empty
during that preedit. The initial miss followed by ArrowDown in
`local-miss` and `control-miss` instead leads to different selections.
See `combo917/target/rust/rescore-y5bwysyo` and the report digests in
`combo917/target/work/compared.json`. Paths are relative to
`target/rust`. All three strict comparisons exit nonzero. These
additional cases are outside the earlier six comparison groups.

The candidate reran the two existing Combobox comparisons with the
individual printable keys used by the browser. In
`combo917/target/rust`, `comboboxes-9w1bbvja` and
`combo-edits-001u3lm7` passed 107 and 131 steps per profile.
The 232 images and case scores matched the previous candidate runs.
The 21-step example smoke test passed. Two separate legal option values,
input and popup, survived focus, reopening, selection and blur in a
15-step test. The library and example passed 19 locked offline tests
and all-target Clippy with warnings denied.

The composition checks still exit nonzero. Under the same candidate
directory, `combo-ime-inilcxhd` reports 12 Escape differences and
`combo-ime-8mtek5bm` reports eight differences on canceling over a
selection. The two detailed event reports `combo-ime-8cx8_mb1` and
`combo-ime-z5sx_gel` have 16 differences each, with the same cases
and issues as the CLI825 event group. The candidate used the same
direct text insertion for explicit insert operations and separate
IME commands for composition. The browser replay uses CDP and does
not test an operating system candidate window.

### Combobox activation and pointer release

The [activation recorder](../tools/reference/combobox_activation.cjs)
uses the original React Combobox page. See the
[recording commands](development.md#editable-combobox). The frozen
`comboArrow918/web-reference` contains 58 states per profile, including
dragging out before release and separate Enter, Space and Escape edges.
The DOM click fixture runs through the editor and expand button without
a pointer press. Browser document events remain diagnostic.

The recorder rejected several unstable 2x captures at the top right
corner. A new run captured the entire dark 2x profile. Five consecutive
copies of every accepted PNG matched, including the content-addressed
copy, with the same GPU configuration. No unstable frames or software
rasterization results were admitted. The separate cancellation recording
`comboArrow918/cancel-checked-Iyfcje` is outside the 232-state comparison.

The [replay](../tools/combobox_activation.py) checks behavior, geometry
and pixels. It records six flat samples per state separately. An error
above one channel level at any of these points fails the comparison.
Original reports below predate the separate flat count. Rechecking each
saved trace and all images produced the same case data and issue list,
plus the flat results in `activation-review-9bnze4j7/summary.json`.
All paths below are relative to `target/rust`.

| Scope | States with differences | Original differences | Flat samples over one | Report |
| --- | ---: | ---: | ---: | --- |
| CLI833 and df19aeb, original component | 144 | 1,307 | 428 | `combo-activation-ha1z4iue` |
| CLI840 and df19aeb, component v8 | 28 | 124 | 116 | `arrow918/target/rust/combo-activation-gr_94rry` |
| CLI842 and e99727c, component v8 | 0 | 0 | 0 | `pressed918/target/rust/combo-activation-xxr1qf2e` |
| CLI842 and e99727c, component v10 | 0 | 0 | 0 | `pressed918/target/rust/combo-activation-tiyh6wvt` |

A fresh v10 run of the updated comparator under
`pressed918/target/rust/combo-activation-ua5p2cs5` also exited zero.
The complete report matched the independent rescoring including every
flat sample.

Both CLI842 runs used 916 steps. All 1,196 box comparisons had zero
edge error. The 232 screenshots were byte-identical between those
two runs. Peak difference at the 1,392 flat samples was one. With CLI840
the remaining pixel failures occurred during the held mouse press on
the expand button. Canceling the mousedown default prevented the
renderer from exposing the pressed node to CSS. The style candidate
keeps a separate pressed target for that case.

The v10 candidate also guarded disabled activation. Before this guard,
a real press on a disabled arrow opened the list. Repeating the
39-step probe with Tab, DOM clicks and real presses at the center,
edge and editor kept the list closed. An independent Escape test
still fails. With the list open, Escape in the editor now stops
propagation. With it closed, pressing Escape while holding the mouse
over the input still loses the release click. Chrome opens the list
on that release. See `pressed918/target/work/escape-v10.json`.
No joint release is implied by these isolated checks.

### Combobox host and Gallery checks

The CLI840 text replacement rerun with component v8 at
`arrow918/target/rust/combo-replacement-sv30icpf` reproduced all v4 cases
and the same eight strict differences. With v4 the search, single-line
and multiline editor comparisons ran 500, 1,496 and 1,168 steps
respectively, with zero issues. See `combo917/target/work/r918.json`.

A separate Gallery run with CLI836, df19aeb and v4 exercised 84 cases
and 7,300 steps, including all four full-page runs. The 228 full-page
images matched the older archive in 224 cases. The other four used
the revised delivery tooltip and matched the newer captures. The
strict comparison still failed eight IME display checks on Escape
and cancellation over an existing selection. See
`gal916/target/v4836/report.json`. This run does not establish the
Gallery result for v10, CLI842 or a combined host.

### Held mouse press and Escape

On the isolated Ruvis revision `33c51af`, CLI842 and the same v10
component as above, the 29-step Escape sequence matched the browser
again. An unhandled Escape no longer consumes a normal pointer release.
The list stayed closed when Escape was handled inside the open editor.
The disabled probe passed 39 steps. See `edge920/target/work/esc920.json`
and `disabled920.json`. The 12 activation sequences in
`edge920/target/rust/combo-activation-for1uffx` passed 916 steps.
All 232 screenshots and case records matched the earlier style candidate.
The new run covers a held primary mouse button. Touch behavior and platform
IME cancellation require separate evidence.

### TagPicker replacement and hidden options

Use `node tag_replacement.cjs` in `tools/reference`. Run
`python -B tools/tag_replacement.py $cli $renderer $reference` from the
workspace. The 26 paths run in light and dark at both scales. Require
exact application history, selected tag order, bubbling input values,
editor text, focus, UTF-16 ranges, composition status and open state.
Use the live editor range during composition. The comparison also requires
the matching DOM option, a stable instance across visibility changes,
and separate checks of the accessible option and list relations.
The native and browser node numbers are local to their respective trees.
Each reference ID must resolve to the same instance within a path.
The visual checks remain in `tools/tag_picker.py`.

The Chrome 159.0.8154.113 recording with Fluent 9.75.0 is
`tagAX920/ready/target/rust/tag-replacement-web-V3wuH6`. All previously
recorded fields matched the original 544 states in
`tag918/target/work/ready/target/rust/tag-replacement-web-NiHUg8`.
In seven states per profile a collapsed editor referred to Ben in the
DOM. The option had no exposed accessibility node. Opening the list
on Enter exposed that same option and restored the controls relation.
The browser sent a real keydown for a typed letter. Direct insertion
and composition updates could leave the list closed.

The earlier comparison used the resolved accessibility relation for
the browser's DOM target. Keep those historical scores separate. It
reported 504 differences with the original picker, 348 on the same-text
and Enter candidate and 88 on the first keyboard and prefix candidate
with CLI841b at `joint920/target/rust/tag-replacement-3pu36e__`.
Of those 88, 56 compare the hidden target across different interfaces.
The remaining 32 concern cancellation over a selected letter and the
following Enter. In this case the native editor restored the selected
letter, while Chrome left the field empty. CLI833 and CLI841b lack
the raw DOM fields required by the current tool.

With the shared keyboard helper in `joint920`, the six older tag picker
matrices passed all 1,244 steps and 1,408 layout checks. Their 312 images
and case records were identical to the previous CLI841b runs. The
combobox replacement run `combo-replacement-gu5nlyas` matched the
previous 148 case records and 32 images. It retained eight differences
on the intermediate preedit state in `space-changed`. These are
isolated component tests.

### Hidden option identity and interleaved input

The Chrome 159 capture `tag-replacement-web-V3wuH6` records the DOM
attribute and the referenced instance even when the accessible listbox
is closed. In the CLI844b and Ruvis 33c51af test workspace `joint923`,
`tag-replacement-t4t3w1im` passed 100 of 104 cases and 536 of 544
observations. Each profile had seven closed references which were
absent from the accessible tree and kept the same instance on opening.
All 60 differences concern cancelling a replacement over selected text
and the next Enter. This test checks more fields than the earlier run.
All six existing tag picker runs passed 1,244 steps and 1,408 boxes.
The 312 images were unchanged. The ordinary combobox, editing and
activation runs passed 428, 524 and 916 steps respectively. The two
older IME runs retained 12 Escape and eight range cancellation differences.

The separate `combo-interleave-web-KtVJe7` capture repeats 33 sequences
under both themes at both scales. The actions and all four profiles are
byte-identical to `interleave-DvxM8H`. The earlier CLI844b trace
`combo-interleave-grzmf366` has 132 cases and 1,120 observations.
The replay `combo-interleave-jc3sodh7` labels that input
`legacy-unsealed` because the original runner did not hash its trace
and commands at capture. It reproduced 428 strict differences across
124 cases. Of 164 click differences, 148 differed only in event trust
and 16 were missing clicks on disabled controls. Simulated input retains
its untrusted flag. Of 148 early active option differences, 72 were
already correct in the final tree of that step. The 60 open and 16
closed final differences overlap the early checks. Keep both readings
and count the original checks once. This interaction-only suite does
not score visual parity.

### Explicit IME replacement cancellation

With the same candidate components, CLI846 and Ruvis 2298281 changed
only four cases in each of three suites compared with CLI844b and
33c51af. `ime924/target/rust/tag-replacement-9nph_b4j` passed all 104
cases and 544 observations. The 16 range and caret IME cases passed
in `combo-ime-z6a8s9of`. The separate keyboard suite retained 12
Escape differences. Ordinary loss of focus, Escape and an empty
preedit before commit are distinct from an explicit cancellation.

In `combo-interleave-c1t3j25g` the selected final letter in Blue is
removed on explicit cancellation and the caret stays after Blu. All
other case records matched the earlier run. The four affected cases
still contain other differences. The 132 cases have 124 failures,
300 differing observations and 412 strict differences. Of 144 early
active option differences, 72 remained in the final tree. The other
combobox replacement suite kept the same eight differences. All 264
images across the basic, editing and replacement runs matched the
earlier captures. `target/rust/verify924.py` checks the seven suites,
including the identities of changed cases and the assertion differences.

### Tag picker Space behavior

Use `node tag_replacement.cjs --space` to collect 18 paths in each
profile. The default remains the original 26. In the CLI846 and Ruvis
2298281 component comparison the first run `tag-space-lln1b9ke` failed
36 of 72 cases. With no current option, Space could choose the first
option. Disabled options could leave the popup open. The revised
component keeps recent character input distinct from list navigation
and closes without selecting an unavailable option. The same example
in `tag-space-q9mzrp0y` retained four input log differences. The actual
field held two trailing spaces. The log span collapsed them into one.

Capture `tag-replacement-web-I5zdW6` matches the original actions and
observations across all profiles. Preserving whitespace on the log span
changed only the four final log strings. All 348 observations in
`pick925/target/rust/tag-replacement-buxefyvg` passed the original
comparison. The 544 observations in `tag-replacement-ilxux4e0` were
identical to the earlier passing run. The local comparison script
`target/rust/verify925.py` checks the two stages separately.

### Closing the combobox while composing

Using CLI846 with the same renderer and Chrome snapshot, the candidate
in `pick925` applied the selected caption to the live editor before
closing an uncontrolled draft through Escape. The same change applied
to a direct click on the field. An equal displayed string does not
trigger another assignment. Only the four `typed-ime-escape` cases
changed in `combo-interleave-h5bjgn_n`. This reduced 412 differences to
360 across 120 of the original 132 cases. These include 164 clicks,
132 active option reads, 60 visible option checks and four option state
reads. The final DOM differed on 60 of 1,120 observations, all open.
A separate ten-path probe over four profiles reduced 160 differences to
96. It still shows extra inputs on focus loss and a repeated last
character after clicking a same-text preedit. These results do not
establish complete IME equivalence.

### Gallery integration with CLI843

The `gal916/joint843edit` matrix used the earlier component pair and
Ruvis 33c51af. All 184 jobs executed 9,720 steps. Of those jobs, 172
had no observed differences. Four profiles of the tag replacement
cancellation produced 36 differences. Escape and range cancellation
in the combobox produced eight. The previous gallery's 7,300 steps
retained the same business states. Forty raw trees included the new
accessibility-hidden focus ring on the label color trigger. The 228
standard screenshots, 56 additional slices and four tag images with
archived counterparts were identical. Twelve new captures have no
archived counterpart. The 28 hidden DOM targets cannot be read on
CLI843 and remain unverified in this run. Later independent component
results do not replace this Gallery measurement.

### Reproducing the composition and focus supplement

The `--composition` mode of both interleave tools uses a separate action
hash for ten paths per profile. Chrome 159 capture
`combo-interleave-web-iOmvjr` reproduces the earlier
`combo-supplement-web-LaVomg` actions and all four profiles byte for
byte. Rechecking both stored native traces against this capture matched
every recorded case, final DOM observation and issue. There were 160
differences before the component change and 96 afterwards, over 40
cases, 284 observations and 852 steps. Both cross-mode negative tests
rejected the mismatched action lists. The subsequent direct native run
`combo-interleave-ifclxb9y` reproduced the revised trace's 40 case
records, 96 differences and final DOM readings. All 284 observations
were readable. Sixteen differences were click trust flags. Direct
focus transfer during preedit produced extra input events in two paths.
Clicking the editor during same-text preedit and committing appended an
extra letter. These sequences remain open. The default-mode replay
`combo-interleave-yf75f8kr` retained all 360 strict differences.

### Disabled combobox arrow experiment

In `aria927` the button retained its HTML type and used
`aria-disabled` with a negative tab index while disabled. The existing
press and keyboard guards kept the popup closed. Replaying both disabled
paths per profile restored the four clicks per profile missing in
`pick925`. One was a scripted click. The other three were pointer
clicks and still differed in event trust. The eight cases therefore
retained 12 strict differences, all in the click event's trusted flag.
The remaining fields, including focus, disabled state, option exposure,
value and tab order, matched. This test does not compare the button's
HTML tag with the reference span or establish visual parity. See
`aria927/target/work/prior.json` and `candidate.json`.

### Dynamic combobox arrow tab order

`aria927` recorded all 16 previously missing clicks across the original
132 cases. No fields outside those click lists changed. Twelve pointer
clicks still differed in trust and four scripted clicks matched,
leaving 356 differences. Activation passed 916 steps with the same
232 images. A separate dynamic test exposed a gap. When the disabled
state switched off, omitting the tab index still skipped the arrow
in two successive cycles.

Chrome's arrow has an explicit tab index of 0 when enabled and -1
when disabled. The revised `dynamic929` probe kept the same mounted
arrow through both cycles and passed all 20 states and 60 steps.
Forward and reverse Tab included the enabled arrow. Enter opened the
list and Escape closed it. The dynamic probe replaces the disabled
fixture, so its whole-suite output cannot be used for the original
comparison. `focus930` retains the two original fixture files and
uses the same revised component. Its eight disabled cases retain
only the 12 pointer click trust differences.

### Combobox disabled traversal and arrow identity (931)

From tools/reference run `node combobox_toggle.cjs`. After preparing the library
and combobox example, run `python -B tools/combobox_toggle.py CLI RUVIS REFERENCE`
from the workspace with the printed directory. This is a behavior test. The four
offline Chrome 159 / React 9.75.0 recordings each have 20 states. They use
Ctrl+G twice per cycle to disable and restore the same component, Ctrl+J to
click the disabled arrow by script, Tab in both directions, Enter and Escape.
Compare focused label, editor and arrow disability, expanded state, stable arrow
identity within each run, click count and event history. Numeric tabIndex is
checked only on the browser side. Native traversal is tested by actual keys.

With CLI846 and Ruvis 2298281, the isolated nullable tabindex version missed
the restored button on Tab at states 7 and 17 (zero-based). Identical fixtures
and the same combo-toggle-web-ZOAO6Z inputs give 36 strict differences in
toggle931/before (combo-toggle-fhy1m8f5) and zero in toggle931/run
(combo-toggle-yxx0fifg) across 240 steps with explicit -1 and 0. The input
remains disabled while the arrow exposes aria-disabled and still delivers one
scripted click to capture without opening the popup. No click trust is inferred.

The separate focus930 original 132-path interleave run retains 356 differences
across 1,120 states. All 16 missing click observations now arrive. Of the click
comparisons 160 differ only in trust. The other differences remain 132 current,
60 visibleCurrent and 4 domOptions. The 12 activation jobs (916 steps) have
identical cases and 232 byte-identical PNGs to pick925. The modified dynamic929
fixture is excluded from this comparison.

### Preedit with a pointer in the same combobox (933)

Replayed the same 40 composition paths (iOmvjr, 284 observations, 852
steps) twice with CLI846 and the pick925 component sources. The two
plans, commands and expected fields match. The isolated Ruvis cf7caae
probe keeps the composition replacement range separate from pointer
selection. At selected-ime-editor step 10, replacing the final e of
Blue now commits Blue at UTF-16 offset 4. Previously the click ended
preedit and the e was appended, yielding Bluee at offset 5. The value,
selection, history, DOM option and input differences cleared at all four
profiles. The report went from 96 to 76 differences with no new ones
(pointer933/target/rust/combo-interleave-9eipuz0p/delta.json).

The remaining 76 include 16 click trust fields, 16 focus-transfer
history/input fields, 28 same-text Escape fields and 16 active option
fields. Preserve the separate explicit cancel and Escape paths.
This probe has not replaced the 2298281 baseline.

## Review pages

Run `node review-pages.cjs` from `tools/reference` with the pinned Fluent
9.75.0 packages. From the repository root run
`python -B tools/review_pages.py CLI RENDERER REFERENCE`, using the printed
reference path relative to `tools/reference` or its absolute path.

The Rust and React drivers read the same action sequence from
`examples/providers/ReviewPages.json`. The native runner moves the pointer
to the center of the browser control in the preceding frame before pressing
and releasing it. Both paths test forward and backward navigation, a menu
jump, and closing help by Escape and by button. The React carousel uses the
three cards and waits for its slider to settle before taking five samples.
Only settled frames are compared. The Rust example changes the current topic
without animating a slide transition.

Check the active topic, focus, disabled and expanded states, and all control
and popup bounds. Apply the one CSS pixel edge limit, the one-level flat
background limit and the 1% limit for pixels over eight RGB levels to each
viewport and each control, heading and slide region with a four-pixel margin.
The original example clipped the menu shadow and constrained the help surface
to 320px, stretching the action button and letting the help text overflow.
The example now lets help size to its contents, keeps the menu shadow visible,
and extends the themed background through the full 420px window.

On CLI 847 with Ruvis 2298281 the recorded pointer sequence went from
126 issues to zero. Both independent React captures passed the existing
thresholds. Each frame was stable across its five samples. Between runs,
51 of 52 screenshots were identical. The first keyboard opening of help
in dark mode at 1x differed by one channel level at 300 pixels.

## Editable Combobox and freeform input

The three React 9.75.0 recordings use the same 480 by 520 viewport, light and dark themes, and device scale factors 1 and 2. Each browser state must retain one PNG hash across five captures. The default and editing profiles share one native app. The freeform example uses a separate app. Both apps record all four profiles. The checker scores every visible control and popup region on its original page, including the four CSS pixel margin.

On Windows with Chrome 159, CLI 894 and the Ruvis change at `159a559`, the default and editing profiles passed 952 steps and 232 image pairs. Freeform passed 1,076 steps and 264 image pairs. All 3,288 regions passed the existing bounds and raster thresholds. A separate comparison with the earlier default and editing captures found identical native screenshots and unchanged events, diagnostics and steps. Across both generations, 728 image pairs contained 420 unique pairs.

Freeform covers an unmatched draft on Escape, Tab, focus leaving the widget, reopening by mouse with automatic activation enabled or disabled, editing again and selecting an option. Reopening after typing a prefix uses the selection and automatic activation policy. It does not repeat the pending prefix search from the previous opening. The example wraps its event history inside the viewport. The keyboard to mouse transition depends on recording the input source even when the arrow prevents the default mouse action.

This result covers single selection and an uncontrolled, unfiltered ASCII draft. Controlled freeform editing, multiple selection and real system input methods require separate traces. These cases do not replace the existing composition and pointer comparisons. See [the developer guide](development.md) for grouped capture and offline replay.

The same component on the earlier Ruvis revision `2fa49aa` also ran eight existing interaction suites through four native entry points. Across 268 cases and 5,088 steps, the initial, intermediate and final observations matched the archived CLI 894 run. The original strict result still has 284 field differences on 192 paths, with no final-state failures. These include input method comparisons that remain open.

With Ruvue `1d30a799` and Ruvis `9fa8a06`, we replayed 36 of those cases using the original inputs and references. Moving focus from a composing editor to another control now commits the draft once. The eight unexpected input events and eight associated history differences disappeared. Of the original 92 differences on these paths, 76 remain across 768 steps. They concern click trust (44), early active-option observations (28) and option lists (4). The settled active options match in all 260 observations. See [audit group 1405](audit-remediation.zh-CN.md) for the evidence and scope.

The follow-up mouse checks used the three primary-button actions in Dropdown and TagPicker after keyboard navigation. All 12 cases reused the two hosts from the 24-case replay. The 48 frames, 412 regions and 232 steps passed with their separate React references. The previous Dropdown archive has a different option implementation, so we checked the new run against the browser directly.

## Single selection and option changes

The selection changes check compares 44 light 1× cases and 189 settled states
against Chrome 159. It checks the editor, selection, popup, exposed rows,
resolved active item, callback payloads and order. For three closed states,
Chrome retained a reference to an absent node. The Rust editor clears this
reference. Record those unresolved IDs separately. Timing, native event trust
and desktop IME input are outside this check.

## Editable multiple selection

The isolated [Multiple example](../examples/comboboxes/src/Multiple.rv) compares
local selection, acceptance and refusal on one page. With Chrome 159, Fluent UI
React 9.75.0, CLI894 and the Ruvis candidate `bebfcdf`, light and dark themes
at 1× and 2× covered 1,272 steps, 308 image pairs and 5,260 boxes. The largest
edge difference was zero. All frames and local regions met the existing pixel
limits. The separate single selection, editing and freeform comparisons kept
all 496 native images and their event and step records unchanged.

Additional light 1× checks covered stable states, callback order and
accessibility fields. All 19 interaction cases and 16 controlled update cases
matched. Without `selection-revision`, 27 of 28 mode changes matched.
The remaining case, `sameControlled`, retained nine field differences when
the parent accepted a fresh collection with equal keys. With an explicit
selection revision, all 28 cases matched the same browser trace and assertions.
Both results stand. These checks leave intermediate event timing and real
system input methods open. See [controlled updates](development.md#multiple-selection-and-controlled-updates).

## SpinButton value requests and display precision

The Bindings example compares nine editors together in four theme and scale profiles. Each profile records 57 observations. The checks cover controlled acceptance, rejection and rewriting as well as local values. With precision 0, a bound value of 1.25 displays as 1. Pressing Home with a minimum of 1 must request 1 until the model equals 1. The component now compares against the model before rounding the display.

On Chrome 159 and CLI 894 with Ruvis at `2fa49aa`, the two Bindings runs had 244 and 8 field differences respectively. The eight remaining differences were present in both runs. After ArrowUp and Home in the accepting controlled editor, the caret was at the end of the value in the native editor and at the start in Chrome. The corresponding local editor matched Chrome. Both Precision runs passed all 84 observations each.

An additional Bindings run on Ruvue `c8cc5684` and Ruvis `9fa8a06` matched
all 228 observations against the same Chrome data. The accepting editor's
caret was at the start after ArrowUp and Home in all four profiles. The
archived CLI 908 capture had already matched these observations. This
check covered Bindings only. See [the audit log](audit-remediation.zh-CN.md).

Eleven earlier SpinButton comparisons shared four native entry points. Both versions produced identical reports for 178 cases and 3,622 steps, retaining 578 differences across 41 cases. These results and the four-profile Bindings results remain separate. Recheck both Bindings and Precision recordings together using the [developer guide](development.md).

## SpinButton repeat with a changing owner

With CLI894 and Ruvis `159a559`, the HoldModel page compares 124 presses across the two themes at both scales. The reference uses Chrome 159.0.8154.113 and Fluent UI React 9.75.0. The native hold follows the last rendered value when the parent writes a new one, keeps its original step until release, and consults the current limits. A tick that would return to the initial value sends no request. A later parent write can still affect the next tick. A tick from empty proposes at most one step from the minimum or zero and stops.

Matching press histories, displayed values, raw numeric attributes and sampled button states increased from 48 to 108 out of 124. The revised capture retained 184 field differences over 1,984 states. It triggered no additional requests at the two checks after release. The maximum measured edge error was zero. The eight page comparisons passed. Four of 1,040 local crops exceeded the pixel limit, all on the increment button in ChangeMax.

* ParentOnly changes unrelated parent state. React renders the child again and repeats 4. The Rust component receives unchanged properties and continues to 5.
* ChangeMax lowers the upper limit to 4 during the hold. React retains the earlier limit for that press and reaches 6. The Rust control stays at 4. A short focus transition also varied between browser recordings.
* Ceiling and Floor disable a button while it is pressed. React keeps requesting its boundary value after release until the pointer leaves. The native pointer release stops the timer.

These comparisons supplement the earlier SpinButton suites. The strict counts include differences that repeat across states and profiles. The two page samples measure initial and final pixels only. The trace does not verify every intermediate frame or the complete platform event stream.

### TeachingPopover header and guide replay

The Gallery uses a text glyph in a 12 CSS pixel icon slot. Its line box
is 16 pixels tall. Centering the slot content on both axes aligns the
glyph with Fluent UI React 9.75.0 without changing the slot size. The
standalone teaching examples use SVG icons.

The guide check now scores the header, icon and dismiss button alongside
the seven footer regions in each open frame. It uses the same four-pixel
margin, one CSS pixel edge tolerance and one percent limit for pixels with
an RGB channel difference above eight. The previous Gallery capture
failed the icon check in all 52 open frames across both themes and scales.
A two-page regression covering all four profiles found zero pixels above
eight in each of the three header regions after the change. The panel
still has small differences within tolerance. These measurements cover
the popover relative to its origin. The trigger position is outside this check.

### Card previews, option marks, table actions and tag picker buttons

Run `node edge_direction.cjs` from `tools/reference` and set
`$EDGE_REFERENCE` to the printed directory. Prepare the library in a
development checkout after binding changes. Run the following at its root.

```sh
python -B tools/edge_direction.py "$CLI" "$RENDERER" "$EDGE_REFERENCE"
```

The Cards example switches the provider from LTR to RTL and back while
two columns retain a local direction. Each run captures both themes and
both scales in one matrix. It checks 360 regions, the full viewport, flat
samples, 1,476 geometry comparisons and restoration of the initial frame.
The aligned label edge is measured inside the picker button. The table
check uses on-screen action bounds so it also accepts recorded translated
controls with the same geometry.

For CSS edits, keep the same source directory, executable, native renderer
and cache. Rerun the small matrix with the changed styles. Check `cached`,
`rebuilt` and the executable hash to verify reuse. Confirm that the specific
edited area changed as expected. A saved run cannot validate new styles.

Table fixtures in `tools/tables.py` also collect all four profiles in one
matrix. Keep the fixture flag, such as `--actions`, before the replay flag.
Append `--recheck <run>` to either script to rescore the complete capture
without starting a host.
The current baseline requires a matching Ruvis receipt. Historical captures without a receipt
stay in the archive and do not enter acceptance.

### Navigation row hover timing

Run `node nav_hover.cjs` from `tools/reference`, then
`python -B tools/nav_hover.py CLI git REFERENCE` at the workspace root.
Use Fluent UI React 9.75.0 and a 320 × 228 viewport. Traverse Calendar,
Home, Apps and Settings in order and then leave the list. Capture idle and
0, 50 and 100 ms after each move. Compare the outgoing and incoming rows
on the same frame, including the selected row and its marker. Cover light
and dark, 1× and 2×, both motion preferences, medium LTR and small RTL.
Keep five identical browser images per sample. Require matching button or
link, name, target, current page, row order and direction. Row edges and
sizes may differ by at most 1 CSS px. Compare each row plus 4 CSS px and
the viewport separately, allowing at most 1% of pixels above 8 per channel
in each. Require flat backgrounds within 1 per channel, including during
the transition, and restoration of the idle image after leaving. Record
the browser's actual transition duration under each preference.

The nav1373 capture used Ruvue 1c12c27 and Ruvis 1e48f52. React's
background transition ran for 100 ms under both preferences. One native
host ran 8 profiles and 376 steps. All 128 frames and 640 regions passed.
The 512 row boxes and all flat samples matched exactly. Full-frame peak
channel difference was 0 in light and 1 in dark. The offline recheck
matched the first report. This fixture excludes the expanded category
animation and the separate navigation text compositing differences.

### Navigation category motion

Run `node nav_category_motion.cjs` in `tools/reference`. Run
`python -B tools/nav_category_motion.py CLI git REFERENCE` at the root.
Use a 540 × 212 viewport with two columns. Tab to each header and use
Enter to open and close it. Include medium LTR with two rows and small RTL
with three rows. Compare both themes and scales 1 and 2. Pause the browser's
own animations at 0, 50, 75, 100, 125 and 150 ms and finish at 200 ms.
With reduced motion compare 0 and 1 ms. Require five identical browser
captures per state, exact focus, expanded state and label order, including
removal after exit. Compare header and following bar edges and sizes to
within 1 CSS px. Check visible row positions relative to the header and
clip, preserving natural row heights. Score each header, its 20 px icon
slot, the complete reveal area, each visible child at its natural height
and the following bar independently with 4 CSS px margins. Keep the full
reveal region even when just one child is visible. Report the additional
child regions separately when comparing with historical scores. A child
and its enclosing region can fail in the same frame. Each crop and the
viewport may have at most 1% of
physical pixels with any channel error above 8. Sample solid header and
bar interiors to within 1 level per channel. Keep intermediate differences
even when both endpoints agree.

The nav1374 matrix ran on Ruvue 1c12c27 and Ruvis 1e48f52 using
`examples/nav/src/CategoryMotion.rv`. The 8 profiles contain 480 steps,
160 frames and 1,280 regions. All 856 measured boxes were within 0.015
CSS px and the 320 arrow regions had peak channel error 4. All 48 idle
and settled frames were within 8 throughout. The strict report remains
open with 32 failed regions on 28 frames. Of these, four bar crops also
include text in the margin. Across all frames the 27,170 pixels above
8 lie in 92 visible subitem rows. The browser used subpixel text where
the host used grayscale during the transition.

The separate nav1374b control replaced the transform hint with an
explicit zero-depth translation on the group. That produced 48 failed
regions, including 16 at rest. The first version is used in the library.
The original captures and hashes are indexed by
`target/rust/integration932/nav1374/transfer.json`. Keep both reports
and check the original eight profiles after the rendering issue is resolved.
The Nav and Providers generated entries were checked. Refresh Gallery
in the next joint build to pick up the changed subitem group factory.

### Split navigation density and reveal

Run `node nav_split_motion.cjs` under `tools/reference`, then
`python -B tools/nav_split_motion.py CLI git REFERENCE` at the root.
Use Fluent UI React 9.75.0 in a 320 × 224 viewport. Include action-only,
toggle-only and paired controls, both densities and directions, ordinary
and category rows. Compare entry, movement between main buttons and
departure at 0, 50, 100 and 150 ms. Tab through every control, activate a
toggle and compare focus and checked state. Include both motion preferences,
two themes and both 1× and 2×. Require five identical browser captures per
state, exact accessible names, roles, order, link targets, current page,
focus and pressed state. Allow 1 CSS px for each edge and dimension of
each control, label and icon. Check the viewport and each button and icon
region separately, with 4 CSS px around each region. At most 1% of the
physical pixels in each area may exceed 8 channel levels. Require flat
background probes within 1 level. Keep intermediate and settled results
separate from the historical stationary pointer test.

The first browser pass missed three reduced-motion starts. Freezing the
transitions in the mousemove and focusin handlers captured the complete
track set in all eight profiles. The buttons use a 150 ms fade shortened
to 0.01 ms with reduced motion. Both profiles keep the 100 ms background
transition. The fixture includes 40 px and 28 px rows and a link in RTL.

With Ruvue `1c12c27` and Ruvis `1e48f52`, one Rust host ran 912 steps.
All 280 frames and 4,760 padded region checks passed. Flat probes differed
by at most one level. All control and icon boxes matched, with up to 1 px
between the text range and the native line box. The host exposes the SVG
viewport as a div under a span and paints a focused command last. Scoring
resumed from the original trace using stable initial IDs and checking the
actual Tab order, focus and pressed state on every frame. The independent
pixel audit also passed. At 1×, each of 28 frames with secondary focus
had seven pixels over 8 (196 total, peak 46). At 2× none exceeded 8.
The records in `target/rust/integration932/nav1375` include the original
capture, the corrected scoring receipt and the remaining differences.
The Gallery snapshot needs the new split item factory at its next joint
generation. No Gallery build was run.

For future settled comparisons, pass `git` as the renderer to
`tools/nav.py` and `tools/nav_toggle_life.py`. Both check the resolved
host against the workspace pin. The settled screenshot suite advances
150 ms after each action so the 100 ms row transitions can finish, as
they do in the browser's `settle` helper. Earlier 32 ms runs retain
their original scores. The 11 settled scenario plans were checked offline
against the original actions. The toggle lifecycle plan was checked
separately. None of these historical suites was replayed.

### Inline navigation drawer direction and size

In `tools/reference` run `node nav_drawer_direction.cjs`. At the root run
`python -B tools/nav_drawer_direction.py CLI git REFERENCE`. Compare Fluent
UI React 9.75.0 at 644 × 324 with light and dark themes, scales 1 and 2
and both motion preferences. Place an inline start drawer of unspecified
size beside an explicit small end drawer. Use Tab and Enter to change
the provider direction and restore it, then repeat the change. Traverse
both bodies, disabled rows and footers using the keyboard in RTL. Compare
settled frames only, after all finite browser animations finish. Require
five identical browser captures, matching labels, roles, focus, disabled
state and selection. Measure each landmark, header, body, footer, row and
label to within 1 CSS px on each edge and dimension. Check the viewport,
each drawer, each part, each item and each active indicator separately
with a 4 CSS px margin on component regions. Allow at most 1% of pixels
per region with any channel difference above 8 and at most 1 level on
flat samples. Require restoration of the focused LTR frame.

### Compound choice colors (RF-05)

Use `node choice_themes.cjs` in `tools/reference`, then
`python -B tools/choice_themes.py CLI git REFERENCE` from the repository root.
Freeze five identical Chrome frames per state using Fluent React 9.75.0,
960 × 288, web light and dark, 1× and 2×, reduced motion. Compare a
custom compound palette, a nested Teams dark provider, the default provider
and controls without a provider. Change the palette to override ordinary
brand background alone while switching the nested provider to Teams high
contrast. Restore the first palette. Check keyboard focus, indicator hover,
press, disabled hover and pointer movement onto switch and radio labels.

Require identical names, roles, checked/mixed state, required and disabled
state, and keyboard focus. Compare root, input, label and indicator edges
and dimensions within 1 CSS px. Check each viewport, each control and each
indicator separately. Expand component crops by 4 CSS px and allow at most
1% of pixels with any RGB channel differing by more than 8 per region.
Require channel differences at most 1 on flat indicator fills, straight
checkbox borders, mixed marks, radio centers and switch thumbs. Preserve
the original differences even if the computed colors agree. The Teams
high contrast palette is separate from OS forced colors.

### Narrow dropdowns (RF-01)

Run the browser command in `tools/reference` and the matching native command
from the repository root. Keep the two sets of references in separate folders.

| Browser setup | Browser command | Native command |
| --- | --- | --- |
| Page DPR with a 100% process scale | `node dropdown_narrow.cjs` | `python -B tools/dropdown_narrow.py CLI git REFERENCE --pixel-grid logical` |
| Process scale and page DPR set together | `node dropdown_narrow.cjs --device-grid` | `python -B tools/dropdown_narrow.py CLI git REFERENCE --pixel-grid device` |

New references must declare the same grid and Chrome version in all six
profiles. Keep the JSON hashes in the report alongside the image pairs.
For offline review use `dropdown_narrow_logical` or `dropdown_narrow_device`
with `visual_recheck.py`. Reserve the original `dropdown_narrow` suite for
captures without a matrix grid setting and unmarked references. Check the
source of unmarked files independently before comparing them.

Use React 9.75.0, 736 × 336, light and dark, 1×, 1.25× and 1.5×, reduced
motion and five stable frames. Compare the default 250px field with 180px,
108px and 96px fields. The reference sets an ellipsizing caption through
the button slot and an independent 250px listbox. Cycle English, simplified
Chinese, traditional Chinese, Japanese and Korean, scroll the container
by 32px, then open the rightmost field. Move, accept, reopen, move and
dismiss the list. Keep the full value and accessible name, selection,
active option, expanded state and focus exact. Compare trigger, caption,
arrow, listbox and option edges and dimensions to within 1 CSS px. Require
the arrow to fit inside the trigger and the list to fit the viewport.
Score the viewport, each field, caption and arrow, and the open popup and
its options with the standard 4 CSS px expansion, at most 1% of pixels per
region above an RGB channel error of 8, and at most 1 on flat samples.
Keep geometry, semantic and pixel differences separate.

### Icon targets (RF-02)

Run `node icon_targets.cjs` in `tools/reference`, then
`python -B tools/icon_targets.py CLI git REFERENCE`. Use React 9.75.0 in Chrome
at 448 × 192, light and dark, 1×, 1.25×, 1.5× and 2×, with reduced motion
and five identical frames per state. Compare small, medium and large
icon-only buttons, one caller-sized 45px square and an ordinary text button.
Measure both the 14px and 21px icon boxes, their SVGs and adjacent text.
Require exact focus, accessible names, decorative icon exclusion and click
counts across Tab, Space, hover, press, release, interior and exterior hits.
Check each box edge and dimension within 1 CSS px and the custom target's
width and height at exactly 45 CSS px. Compare visible caption font size,
weight and line height. Apply the standard 4 CSS px margin, 1% pixel limit
above 8 and flat-sample limit of 1 to each control, icon, adjacent label,
count and the viewport. Keep all fractional-scale differences in the report.

The native inspector resolves `Text` to its button. For the anonymous caption,
use the captured native view to resolve all default-size style variants in
both themes. Require one font tuple, a matching glyph run and the measured
line box height on every frame. Preserve the unmodified inspect records.
The 45px example on Ruvue `63b12b80` and Ruvis `883392b8` passed the
geometry and input checks. The original pixel gates still flagged 915 of
1,560 overlapping regions across 104 frames.

On the same 104 reference frames, the later baseline (`c8cc5684` and
`9fa8a06`) flagged 74 regions. Ruvis `1051c74` kept sharp inset shadows
on the fractional border contour and avoided redundant rounded clips on
fully enclosed pictures. With Ruvue `1b8e3ac0`, all 2,288 boxes matched
exactly and all 1,560 regions passed. Across the viewports 1,524 pixels
still exceeded 8, including four new positions on the focused small button
at 1.25×. See [the audit log](audit-remediation.zh-CN.md).

### Ownership and linked dependencies

Reproduce raster and blending differences with direct Skia operations first.
Use the same glyph origins, color type, alpha type and surface properties
on both backends. Verify Ruvis layout, clipping, draw order and invalidation
against those operations. Check Ruvue style evaluation, serialization and
host generation before changing a Rufluent control. Keep a discrepancy at
the first layer that reproduces it. Do not adjust an upstream component
to offset a downstream error.

The Windows verification for Ruvue `cdc86327` and Ruvis `5a191d1` compared
238 bundled files against the Ruvis Git tree. The CLI sample and a Rufluent
button sample used separate caches. Both linked the same sources for
`ruvue-runtime`, `ruvue-view`, `ruvue-web` and `ruvis`. The generated
`ruvue_api.rs` files and ICU data matched byte for byte. The raw Cargo
fingerprints include cache paths. Only the four verified ICU paths were
normalized for comparison. Keep the raw values alongside the comparison.

The counter sample covered a passing action and an intentionally incorrect
expectation. The button sample checked that a click changed the displayed
count and that the target measured 45 × 45 CSS pixels. These checks establish
the host identity and the specific interactions exercised. They do not
certify visual parity across the library.

### Targeted checks on the same renderer

The following comparisons keep the original Chrome images, scales and
thresholds. Regions can overlap. A passing subcheck does not close the
whole image comparison.

| Scenario | Observed result | Remaining region failures |
| --- | --- | --- |
| Table resize, 144 frames | All 864 boxes matched. The 240 original separator samples differed by at most one channel level. The updated sharp inset removed 1,024 pixels over the threshold. | 684 |
| Navigation drawer, 96 frames | All 192 marker failures cleared. The largest marker channel difference was 1. | 528 |
| Category motion, 160 frames | Across 216 labels, 92 LCD versus grayscale mismatches cleared. The largest layout error was below 0.015 CSS pixels. | 81 |

For category motion, both component versions used the same renderer.
The group now measures the rows directly and releases the vertical clip
after expansion. The comparison used 480 actions and both motion settings.
The number of failing regions fell from 107 to 81. The number of pixels
with a channel difference greater than 8 fell from 88,066 to 68,484 with no
new locations. The earlier 32 failures on the previous rendering engine
remain a separate historical result. Matching the antialiasing mode does
not guarantee the same glyph coverage. The exact number of colored pixels
still differed on 34 of the 216 labels.

Across 1,152 drawer text regions, the final native images matched a
direct Skia Raster text sample within one channel level. Both showed
165,078 pixels over the threshold against Chrome. A higher surface
contrast reduced the maximum difference in the sample to 2, but the same
setting exposed two strict Raster versus Vulkan failures in independent
Skia tests. These figures describe the earlier rendering path.

### Windows text and SVG verification on Ruvis d9e9610

The Skia SDK is unchanged. Ruvis now sets the text contrast for both
Windows surfaces. Opaque labels and fields share a drawing path for
overlapping LCD masks. The original pixel comparisons still apply.
Ruvue `6d6db1f9` passes eight-digit colors directly to Ruvis for
translucent SVG paint.

The drawer comparison reused the 96 reference frames and 376 actions.
Across all 1,152 text regions, the count of pixels with a channel
difference greater than 8 fell from 165,078 to zero. The maximum channel
difference was 2. All drawer regions passed, including the selection
markers. This check covers the measured labels. Strikes with more than
256 glyphs or more than eight overlapping layers use the original
single-blob path, where device rounding can still differ.

The table resize check matched all 864 boxes in 144 frames. The 684
previously flagged regions passed. The largest channel difference was 1.

The category animation retained the reference antialiasing mode on
all 216 rows. Ten rows still differed in the number of colored edge
pixels. Across 160 frames, 20 of 1,280 regions exceeded the threshold,
down from 81. The comparison with the preceding capture removed 48,972
pixels over the threshold and added 1,244 at new positions. The 20,756
remaining pixels include those new positions. The largest channel
difference was 89. The animation remains open for Ruvis investigation.
