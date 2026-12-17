# Rufluent design system and development guide

English · [简体中文](DESIGN.zh-CN.md)

Rufluent targets Slint 1.19.1 and Fluent UI React v9 9.75.0. Use the [component inventory](catalog/coverage.md) to locate native declarations and web integrations. See the [Chinese guide](DESIGN.zh-CN.md) for additional component tests.

[UTF-8 encoding](docs/encoding.md)

## Scope and dependencies

- Maintain a neutral library. Applications import Rufluent and own their business behavior, extended shortcuts, runtime objects and nonstandard controls. No application dependency may enter the standard library.
- Public Slint controls use the R prefix. Internal helpers may change. Compare a candidate API to the pinned upstream declarations before adding it.
- Import leaf modules directly. Keep the Gallery, browser reference, application host and performance harness separate. Preview controls with local sample data and callbacks, without linking application runtimes.
- The Rust alpha exposes avatar helpers. A Cargo build alone does not validate the Slint sources. Preserve [Microsoft notices](licenses/microsoft-fluentui.txt) and [icon attribution](icons/README.md).

## Daily iteration

Start with `npm ci --prefix reference` and install Slint viewer 1.19.1. Use `./gallery.ps1 buttons`, `./gallery.ps1 theme` or a focused Gallery page. Edit and save the relevant Slint file. A visual change must be visible without recompiling Rust. Use local models and callbacks in gallery/only-*.slint for reproducible input. Templates ending in .slint.in are the editable source for generated provider examples.

Track save-to-visible feedback separately from cold build, warm build, Rust logic changes and first interactive frame. Record tool versions, renderer, scale, hardware, cache state, sample count and warm-up. The verification scripts store generated results under `.local/`.

Split large generated outputs by feature. Limit build-script reruns to actual source and resource dependencies. Reuse incremental development artifacts. Compare optimized release builds separately. When timing regresses, isolate template generation, Slint compilation, Rust compilation, linking, font discovery and first paint before changing the architecture.

## Windows verification dependencies

Run `python -I tools/windows-lcd.py` before building the native verification binaries directly. The script uses Cargo's registry cache and requests missing pinned archives through `cargo info`. It checks SHA-256 before extracting sources under `.local/windows-lcd`. A checksum mismatch stops preparation. Use `--uia-only` for the accessibility adapter without the renderer.

For offline verification, prepare the patches and build the desired test binary once while online. The three patch archives alone do not include the remaining Cargo dependencies, the Skia binary or the npm reference tools. Set `CARGO_NET_OFFLINE=true` to disable Cargo network access. Run `python -I verify/windows-cache.py` with network access to test initial downloads, offline reuse and checksum failures in a temporary Cargo home.

## Visual foundations

RFieldFrame joins the bottom stroke to the sides along the corner arc. RTextArea preserves fractional CSS border widths and leaves the final partial pixel row to the outer outline. Run `pwsh -NoProfile -File verify/textarea-dpi.ps1` to compare Windows Skia snapshots with Chrome at 100%, 125%, 150%, 175% and 200%. The suite covers nine themes, both directions and 30 unfocused examples per combination. It samples 10,800 straight edge regions and 5,400 bottom corners separately from the text. Each scale must average below one RGB level of absolute error on straight edges with every strip below five. The four enabled, valid outline examples in each case must average below ten on corners. Every corner must stay below thirteen. Use `-Replay` to reuse Chrome captures.

Use `pwsh -NoProfile -File verify/textarea-dpi.ps1 -SingleLine` for RInput. It uses the same five scales and nine themes, adding the underline appearance to the other five. Single-line borders are 1 CSS px with a 2 CSS px focus line, including custom themes. Focus keeps the pressed outline after the pointer leaves. The disabled shadow appearances keep the outside shadow over a transparent surface. The four interaction states use the same theme and direction combinations as the multiline suite.

Run `pwsh -NoProfile -File verify/textarea-dpi.ps1 -Search` for RSearchBox. Across five scales, the test compares the search and dismiss regions separately in 640 interaction frames. Default icons use the original Fluent SVG paths. Custom icons render the supplied images.

Run `node reference/accordion-spacing.cjs` to compare React inline header margins around the label with Slint caption insets. The 288 cases cover nine themes, four sizes, both directions, an optional icon and both chevron positions. An edge without an icon uses `spacingHorizontalM`. Icons use `spacingHorizontalMNudge` on the outer edge and `spacingHorizontalS` toward the label. This check excludes glyph rendering.

Run `./verify/accordion-inline.ps1` at 100% scale on Windows for Web Light, Web Dark, Studio and Studio Ocean in both directions. Each case replays 11 keystrokes and four clicks across five frames. The comparison covers 432 header, icon and panel regions. Use `-Replay` to reuse local React screenshots and input traces while the reference stays unchanged.

Run `python reference/accordion-dpi.py 125` on a private desktop at one scale per run. Choose 100, 125, 150, 175 or 200 and optionally append `--replay` to reuse React captures at that scale. The comparison checks physical dimensions and scales click coordinates and crop bounds without resizing screenshots.

`AccordionEntry.icon-path` takes monochrome SVG path data in a 20 × 20 view box and takes precedence over the `icon` image. Paths use the foreground color and avoid image boundary rounding at fractional scales.

Run `node reference/accordion-order.cjs` to compare 288 toggle requests, event snapshots and open states against React. Additional Slint checks exercise linear and circular navigation across 54 consecutive disabled rows in a 56-row list. Open-row counting and focus search run in independent batches. Toggles queued during a refresh wait for the count and run in order. Replacing the list cancels outstanding requests and focus searches for the previous list.

In controlled mode, call `self.accept-toggle();` inside `toggle-requested` to apply the proposal. Omit the call to keep the current state. Repeated calls and calls outside the callback have no effect. Either way, `open-items-requested` reports the proposed values. Use `self.enqueue-request(index);` in Slint callbacks to defer further requests until the current event finishes and avoid a static cycle through `request`. For asynchronous updates, set the row `open` flags and call `synchronize()`.

Run `node reference/search-spacing.cjs` to compare React input text insets with Slint layout reservations at rest and on focus. The 432 cases combine nine themes, three sizes, both directions and optional search, dismiss and suffix slots. Each side subtracts its own suffix text width before comparison within 0.05 CSS px. Focused trailing content uses `spacingHorizontalM` for its leading padding, including 16px in Studio and Studio Ocean.

Run `node reference/search-form.cjs` to compare 612 snapshots across 36 configurations in Chrome and Slint. Pressing the dismiss button moves focus to it and retains the input selection. Releasing outside cancels the click. A writable click runs dismissed, requests an empty value and restores input focus. The test compares focus during callbacks, selection endpoints and controlled acceptance, rejection and transformation. Tab and Shift+Tab skip disabled search boxes. The dismiss button has no separate tab stop. After clicking the read-only dismiss button, Tab moves to the next control and Shift+Tab returns to the input. The test then checks typing and Escape again.

### TagPicker form values

RTagPickerInput submits the current input text under `name`. RTagPicker exposes the same `form-value` and `submits-value`. Selected tags do not satisfy a required text input or create extra form entries. Button mode contributes no form entry. Read-only text is submitted but skips validation. Call `check-validity()` to trigger `validation-failed`. Connect RTextEditing.pattern-mismatch for pattern checks. Form reset preserves the query and controlled tags.

Typing sends `input-event` before `edited`. Selecting an existing option still notifies `option-select`. Add it only if absent and remove entries on `dismiss`. When a tag holds keyboard focus, printable characters leave the query unchanged. Space removes the focused tag on release.

Set `min-length` and `max-length` in UTF-16 units. Connect RTextEditing.utf16-length, limit-edit and emoji-backspace as in [the form probe](reference/tag-picker-form.cjs). Selection offsets use UTF-8 bytes. Use `replace-draft(text)` for complete host edits that must preserve decomposed characters. Slint 1.19.1 normalizes keyboard events to NFC. For a standalone RTagPickerInput, observe `draft` to receive the result after clipping. Call `reset-form()` to clear the user-edit length check while keeping the text.

For Rust, export RTextEditing and RLimitedEdit from base/inputs.slint in the generated module. Include [editing.rs](host/editing.rs) next to the generated types, then call `editing::install(ui.global::<RTextEditing>())` once per window. This connects UTF-16 limits and caret correction. Windows also uses system ICU for grapheme navigation and emoji deletion. For HTML patterns, register [PatternValidator](host/pattern.rs) separately as in [the compiled replay](verify/text-lcd/tag-picker-form.rs). The replay uses regress 0.12.0 and serde_json through the optional picker-form feature.

Run `pwsh -NoProfile -File verify/tag-picker-form.ps1` on Windows to compare both the interpreter and compiled Rust against the same Chrome run. They share [the Slint fixture](reference/tag-picker-form.slint). The Rust binary receives only configuration and input actions. The JavaScript runner checks the resulting state after every action.

Run `node reference/tag-picker-form.cjs` for 694 comparisons with React covering form entries, validation messages, selected tags and keyboard event order.

### Button activation

RFluentButton, RCompoundButton and RToggleButton expose `pressed` for the active press and `down` for the pressed appearance. Dragging outside can remove the pressed appearance while the pointer remains down. With keyboard focus retained, Chrome keeps the active styling until release even after the Fluent focus outline disappears. Focus loss cancels pending Space activation.

Run `pwsh -NoProfile -File verify/button-activation.ps1` for 2,016 Chrome snapshots per Slint runner. The test compares focus, keyboard outline, active state, the CSS selector for pressed styling, click history and checked state. It exercises keyboard-first and pointer-first input, repeat, disabled focus, controlled and default selection, and cancelled toggles. The selector comparison does not sample rendered colors.

Run `pwsh -NoProfile -File verify/button-press.ps1` for a rendered pixel comparison. Use `-Replay` to reuse the Chrome images after a Slint change. Run one size per invocation with `-Size small`, `-Size medium` (default) or `-Size large`. Use `-DpiPercent 100`, `125` or `150` for one scale per run. Each run covers rounded buttons, five appearances and nine themes. Each case includes hover, press, drag out, return and release before and after keyboard input. Chrome animations are disabled for the button surface. The comparison reads the live rectangle and corner radius on each frame because keyboard focus can change the height.

Each size records 450 frames and 2,250 samples. The default report is `.local/text-lcd/button-press/pixels.csv`. The small and large reports use sibling directories `button-press-small` and `button-press-large`. At higher scales the directory name includes the percentage before the optional size suffix, for example `button-press-125-small`. The fill and the first fully covered physical row inside each straight top and bottom stroke allow a maximum channel difference of 1. The diagnostic `stroke-profiles.csv` also records partially covered outer rows and inner edge blending over four logical pixels. Those profile samples are separate from the pass count. For example, the 125% Teams light transparent button can differ on the second physical row of the focus stroke. The primary focus check also requires a visible shadow below the button or a bright outline in high contrast. The complete button and upper-left corner each require mean absolute RGB error below 10. In `pressed.png` each pair shows Chrome on the left and compiled Slint on the right. This suite does not measure transition timing.

After capturing all nine size and scale combinations, run `python -I reference/button-press-matrix.py`. It rescores the saved images and writes `.local/text-lcd/button-press-matrix.csv`. A missing or failing combination fails the command. This report describes the saved captures. Rerun the affected native cases with `-Replay` after changing Slint and regenerate the Chrome captures after changing the reference fixture.

### Popover context activation

With `RPopoverTrigger.open-on-context` enabled, Shift+F10 and the Menu key request opening at the center of the trigger. Right-click uses the pointer position. Enter and Space alone leave the popover closed. Escape requests dismissal and focus returns to the trigger when the focused content closes.

For a controlled popover, handle `requested(value, reason)` and update `external-open` to apply the change. A keyboard context request reports `contextmenu` and Escape reports `keydown`. Focus follows the applied state.

Run `pwsh -NoProfile -File verify/popover-provider.ps1` to compare 284 steps in 24 cases with React. The suite checks visibility, focus and callback history for click, hover and context activation in both layout directions. Use `-Replay` to reuse a matching local reference.

Forward changes to the host background TouchArea’s mouse-x and mouse-y to `pointer-moved()` as in [the Popover example](gallery/only-popover.slint). This clears the trigger hover produced by keyboard context activation when the pointer moves outside the control.

Run `pwsh -NoProfile -File verify/popover.ps1` for Windows 100% Winit, Skia Software and LCD text. The suite compares 58 frames and 304 regions. For Shift+F10 and Menu it checks the surface edges, arrow, action focus and trigger fill after Escape and pointer movement.

Run `pwsh -NoProfile -File verify/popover-trap.ps1` to compare 220 React steps in 16 cases with two Slint input sequences each. Both Shift+Tab and Key.Backtab must cycle backward within trapped content. The 440 comparisons cover one or two actions, automatic focus, outside focus and controlled dismissal.

### Button focus borders

Run `pwsh -NoProfile -File verify/button-border.ps1` to check Studio and Studio Ocean small buttons at 100%, 125%, 150%, 175% and 200%. The test advances all four Chrome border transitions together and samples the compiled Slint button at the same 13 times per focus direction. It compares physical border width inferred from layout and total height across 260 samples. It does not compare rasterized edge colors. On these themes the button interpolates between whole physical pixel endpoints and rounds down at each frame.

### Dialog focus and scroll position

Run `node reference/dialog-scroll.cjs --traversal` to compare modal, alert and non-modal dialogs in both layout directions at 400 × 420, 680 × 280, 400 × 300 and 680 × 360. The fixture has 24 lines of content and defaults to Web Light. The test replays 120 React states with both Shift+Tab and Key.Backtab and checks the focused control and both scroll offsets. Use `--theme=0` through `--theme=8` to select a theme and `--replay` to reuse the reference.

Run `python -I verify/dialog-traversal.py` for all nine themes in sequence. Each theme runs on an isolated Windows desktop with a 270-second timeout. Results are stored in `.local/dialog-scroll-traversal-<index>/`. The runner checks all 216 combinations of theme, mode, direction and size, then compares 2,160 focus and scroll states. Add `--replay` to reuse all nine React captures.

The rapid sequence samples keys 60 ms apart. Run `node reference/dialog-scroll.cjs --traversal --theme=7 --settled` for a separate Studio baseline with a 500 ms wait in Chrome and 225 ms in Slint after each key. Both waits exceed the 100 ms border transition. At 100% scale a keyboard-focused Studio button has a 1 px border. On blur, the button keeps this width for the theme’s faster duration, then returns to 2 px. A short dialog restores bottom alignment only within the border height change. This test covers focus and scroll positions, not intermediate pixels at fractional scale.

In the short non-modal layout below 360 px, focus moves directly from the close button to the first action. Moving back to the close button scrolls the surface to the top. Modal and alert dialogs cycle between actions.

### DataGrid sequential keyboard navigation

Run `pwsh -NoProfile -File verify/grid-traversal.ps1` to compare row_unstable and none focus modes with React. The test covers single and multiple selection, grids without selection, sortable and static headers, light LTR and dark RTL. Tab reaches Next after the final selection cell. Shift+Tab and Key.Backtab return to the grid and move back through the header. Clicking Next directly after sorting also starts reverse traversal at the last stop, independent of the previously focused header. Both interpreted Slint and the compiled Rust fixture compare 928 states with React, including the active row, column, row order and selection. Use `-Replay` to reuse the Chrome capture.

### Modal drawer focus

Run `pwsh -NoProfile -File verify/drawer-focus.ps1` to check focus wrapping and event history in both layout directions, with full or compact headers and optional footers. The headless Slint runner replays 130 React steps twice to cover Shift+Tab and Key.Backtab. The CSV records which input was sent.

### Menu first-character search

Run `node reference/menu-order.cjs` for a fresh React recording, or add `--native` to replay it. Windows runs the Slint checks on a private desktop. The probe compares 128 list selections, 64 popup selections and 80 focus changes. With character input, including Ctrl+A, Alt+A and Shift+A, the list searches from the next item and wraps around. Matching disabled commands can receive focus. Search alone never changes checked values. The probe also compares 200 keyboard steps across standalone lists and persistent popups. Enter activates on each key press. Space activates on release at the current focus, including after arrow navigation. Disabled items do not invoke commands. Each step compares focus, checked state, invocation history and checked-value callbacks.

Run `pwsh -NoProfile -File verify/menu-split.ps1` for the split menu and link comparison. Use `-Scale 125` for 125% and add `-Replay` to reuse the reference images for that scale. At each scale, four configurations cover light LTR and dark RTL with an enabled or disabled secondary action. The private desktop receives Windows key messages and Slint pointer events without moving the desktop pointer. The test checks focus and invocation order over 200 frames and 2,440 visual regions. At 100%, 125%, 150%, 175% and 200%, peak regional mean absolute errors were 4.6477, 4.0756, 4.4184, 4.9030 and 3.8974 respectively (limit 10). Each scale also checks eight idle divider strips for a maximum channel difference of 2. Coordinates retain fractional CSS pixels until the final conversion to physical pixels. A link can receive focus through first-character search, but typing while focused on the link does not continue the search. The fixture records navigation requests without launching a browser.

Set `MenuEntry.sub-text` for an optional second line on a command. With the default theme it adds 14px to the 32px row. Split actions share the taller height. MenuItemLink retains its single line. For a monochrome 20 × 20 SVG path, set `MenuEntry.icon-path` to the path commands. When supplied, the vector path takes precedence over `icon`. Leaving the item restores its neutral icon even when focus stays on it.

Run `pwsh -NoProfile -File verify/menu-split.ps1 -Multiline -Scale 125`. Each scale uses 200 frames and 3,440 regions including secondary text, shortcut labels and icons. The last pointer move must restore the initial icon pixels in each renderer. At 100%, 125%, 150%, 175% and 200%, the highest regional errors were 5.6868, 5.3242, 6.7532, 5.5858 and 6.8032 respectively.

### Cascading menus

Set `RCascadingMenu.rtl` to reverse horizontal navigation and prefer opening a submenu to the left. Each level tries the reading direction first and flips if it runs out of room. Supply the trigger’s left coordinate in logical pixels as `anchor-left` and its width as `anchor-width`. The root panel can then align to either edge of the trigger. Enter activates the focused command on press. Space acts on the current command on release. First-character search wraps within the active page.

Run `node reference/cascade-keys.cjs` for 90 React and Slint keyboard snapshots across three levels. Add `--replay` to reuse the browser trace. Run `pwsh -NoProfile -File verify/cascade.ps1` for native keyboard and pointer interaction in both directions, both themes and both edge positions. At 100% scaling the eight screenshot pairs cover 72 regions including the trigger, three panels, three text labels and two arrows per pair.

### Menu trigger keyboard traversal

With RMenuTrigger open, Tab moves to the next control and Shift+Tab moves to the previous one. Escape restores focus to the trigger. Composite hosts can handle traversal themselves by leaving RMenuPopover.traverse-on-tab off.

With `open-on-context` enabled, press Shift+F10 or the Menu key to open the menu at the center of the focused button. Right-click uses the pointer position. ArrowDown, Enter and Space alone do not open a context menu.

Run `pwsh -NoProfile -File verify/menu-traversal.ps1` to compare focus and callback order with React across 390 states in both interpreted and compiled Slint. The suite covers both reverse Tab encodings, reopening, split group navigation and selection. Each letter starts a new search from the following item. For example, S then C focuses Save then Copy. A focused link does not initiate this search. For Enter and Space on Guide, the test compares the browser URL fragment with the Slint navigate callback, checks the invocation log and verifies focus after activation. Disabled links stay focused without navigation. Persistent menus stay open after navigation.

Run `pwsh -NoProfile -File verify/menu-trigger.ps1` at 100% scale to capture 102 frames across eight cases. The test checks 612 regions against React with a mean absolute RGB error below 10 per region. For the keyboard context menu, it also checks all four edges against the React bounds at (88, 49), size 196 × 144, in light and dark themes. See `.local/menu-trigger/proof.png` for selected frames with React on the left.

### Link activation

RLink defaults to a button without an href and an anchor with an href. An explicit anchor without a destination accepts pointer clicks but has no Enter activation. A destination anchor activates once per Enter press. Buttons activate on Enter down or Space release. A span activates on either key down. Keyboard input restores the focus underline after a pointer click.

Run `pwsh -NoProfile -File verify/link-focus.ps1` to compare 704 Chrome snapshots with the Slint interpreter and compiled Rust. The test covers disabled and focusable-disabled combinations, key repeat, focus loss, pointer re-entry and anchor drag cancellation. With Windows Chrome at scale 1, moving at least 4 pixels along either axis cancels anchor activation. Override `drag-threshold` for other host settings. The test starts each drag on unselected text. Browser text selection drag and OS drag payload transfer are outside this check.

### Listbox focus and selection

RListbox starts on the selected option in single selection and the first option in multiple selection. Set `disable-auto-focus` to start without an active option. Arrow keys can navigate to disabled rows, but activation leaves their selection unchanged. Pointer input hides the keyboard outline. Subsequent keyboard input restores it, including keys passed through to the parent. With `controlled` enabled, apply the requested state from `option-select(index, value, selected)` in the host.

RListbox and custom RListboxProvider layouts share `focus-visible-index`. A value of -1 hides the outline. Run `pwsh -NoProfile -File verify/listbox-focus.ps1` to replay 2,240 Chrome snapshots in both interpreted and compiled Slint. For the interpreter alone, run `node reference/listbox-focus.cjs`. The test checks focus, active option, outline, displayed selection and requested changes in both directions with automatic focus and controlled selection independently enabled or disabled.

### Combobox editing and form validation

REditableCombobox sends `input-event` and then `edited` before notifying the host that typing cleared the selected option. With no matching option, Enter closes a single-select list and keeps the draft only in freeform mode. A read-only combobox can open from a printable key without editing the text. RFluentDropdown uses a button and contributes no form entry.

Use `form-value` and `submits-value` for submission. Call `check-validity()` to trigger validation and `reset-form()` to reset user-edit validation without clearing the current draft. For min-length, max-length and pattern, connect RTextEditing as in [the form probe](reference/combo-form.cjs). Run `node reference/combo-form.cjs` for 2504 snapshots covering option hover, disabled rows, dragging between options, pointer presses, drag-out and re-entry, release over the trigger or outside, clear-button focus, Alt+ArrowDown, Alt+ArrowUp, forward and reverse Tab traversal, keyboard, selection, callbacks, focus, validity and submitted entries. The editable Combobox exposes expand-focused and expand-label. With no clear icon, Tab reaches the expand button. Enter or Space toggles the list and returns focus to the input. Escape closes an open list. Closing from the button restores the committed value unless freeform is enabled.

Use `set-selection-offsets(anchor,focus)` with UTF-8 byte positions. Set RTextEditing.committing-text only during inserted-text dispatch so a clipped replacement places the caret correctly. Backspace removes a dangling zero-width joiner separately if a length limit cut an emoji sequence.

Run `pwsh -NoProfile -File verify/combo-form.ps1` to replay the Chrome cases in Slint and compiled Rust. Both runners instantiate RFluentDropdown and REditableCombobox directly and compare the active option with Chrome’s aria-activedescendant after each step. The focus-visible-index property drives the option outline and is compared separately with the visible React option marked data-activedescendant-focusvisible. Unicode replacement cases compare both selection endpoints after each action.

### SpinButton editing and submission

RSpinButton emits `input` and then `input-changed` for a draft edit. Handle numeric steps in `value-requested` and committed text in `display-requested`. Read `form-value` for the current text, including units or an incomplete draft. Only submit named, enabled fields with `submits-value`.

Enter requests submission through `submit-requested` after editing. Read-only inputs can still request submission. The host decides whether to submit, calls `check-validity()` on participating controls and handles `validation-failed`. Use `custom-validity` for an application error. A form reset calls `reset-form()` and leaves the displayed draft and custom error intact.

For UTF-16 length limits and pattern checks, connect the RTextEditing callbacks for utf16-length, limit-edit and pattern-mismatch. See [the form probe](reference/spin-form.cjs) and [editing helpers](host/editing.cjs). Run `node reference/spin-form.cjs` to compare 126 cases and 5,544 snapshots with React.

### Slider value and form submission

RSlider reads `default-value` during startup and snapshots it on the first timer tick. Bind `value` for subsequent host updates. A form reset leaves the current range value in place. Submit `name` and `form-value` only when `submits-value` is true. The painted position uses the clamped value while the submitted value snaps to the step grid.

Bind `changed` for the root change handler. Assigning `input-changed` overrides this forwarding, like a distinct React input slot handler. For a shared handler, bind only `changed`. A declined off-grid controlled change can report the request followed by the restored input value. Use `released` for the commit boundary.

Run `pwsh -NoProfile -File verify/slider-grid.ps1` for 5,852 React and Slint snapshots across 376 cases. The compiled driver separately checks 339 initial and round-trip values, 1,040 key steps and 1,512 drag snapshots. Slot routing, resetting and default updates are tested in the interpreter.

### Rating focus and form reset

Use `default-value` at initialization. The first timer tick snapshots the initial value. Bind `value` for later controlled updates. Switching between full and half steps preserves focus on the same score if it still exists. Removing the focused score clears focus and cancels a pending Space activation.

Call `reset-form()` to restore the backing radio selection without firing `selected`. Read `checked-value` and `form-value` for submission. The rendered rating can differ from the backing selection after a reset. Changing the maximum or step updates the available reset targets. Each newly mounted radio can add a reset target. The last surviving default in option order wins. Shrinking the maximum removes higher targets, and switching to full steps removes half-step targets.

Run `node reference/rating-form.cjs` for 70 cases and 2,144 React comparisons covering direction, pointer and keyboard input, focus, form entries, callback history, resets and option changes.

### Choice validation

RSelect, RCheckBox, RSwitch and RRadioGroupProvider expose `will-validate`, `value-missing`, `custom-error`, `valid` and `validation-message`. Set `custom-validity` to a nonempty string to override the required prompt. Clear it with an empty string. For large models, wait until Select finishes resolving or RadioGroup finishes indexing before checking validity.

Call `check-validity()` for the submission decision. Each failed check emits `validation-failed`. Disabled controls skip validation and suppress the message while retaining the custom error. A focusable disabled Switch still participates. RadioGroup checks the group once, using the first enabled option as the validation target.

Run `node reference/choice-validation.cjs` for 600 comparisons with Chrome in English, Simplified Chinese, Traditional Chinese, Japanese and Korean. The checks cover required and optional values, disabled controls, custom errors and clearing them.

### Radio group form reset

Use `default-value` for the initial option in RRadioGroup and RRadioGroupProvider. For an empty-string option, set `default-empty-value-selected` to true to distinguish it from no selection. Controlled hosts update `value` and `empty-value-selected` together.

Call `reset-form()` on host form reset. Uncontrolled groups restore the default without sending selected or moving focus. A disabled selected option does not submit. The next activation compares against the last option observed before reset, so its callback can differ from a comparison against the visible checkmark. Controlled groups retain the host value.

Run `node reference/radio-form.cjs` to compare both implementations with React. Each runs 43 cases covering validation, submitted values, the complete selected callback sequence, repeated resets and keyboard focus in both directions.

### Text values and form reset

RTextArea defaults to 20 columns and 2 rows. Nonpositive cols or rows use the corresponding default. Bind width to self.preferred-width for intrinsic sizing. The width estimate uses Chromium’s Windows Segoe UI advances and a 15px scrollbar allowance. Other fonts and system scrollbar widths can differ. The textarea Gallery exposes intrinsic, cols, rows and resize. Enable controlled-resize to handle resized(w,h) without replacing the size bindings. Run `node reference/text-fields.cjs` for form values, intrinsic dimensions and bidirectional drag tests.

For `RInput`, `RTextArea` and `RSearchBox`, set `default-value` before the initial event loop turn. The editor snapshots it on the first timer tick. Later changes to that default leave mounted text intact. To own the text, set `controlled: true` and bind `value` to application state. Handle the proposed text synchronously in `edited` (Input and SearchBox) or `draft` (TextArea). Assign the proposed or transformed string to accept it. Leave state unchanged to reject it.

Keep mounted values on host form reset. To clear a form explicitly, update its values. `node reference/text-reset.cjs` compares 648 snapshots of text, required validation, submitted entries and edit history. Chrome performs native form resets. The Slint host keeps the same instances and bindings at those steps.


The same test captures 320 interaction frames at rest after hover, press, release and pointer exit with focus retained. It covers outline, invalid, filled darker and filled lighter shadow fields in Web light, Web dark, high contrast and Studio. Each frame checks four regions. The center bottom strip must stay below 10 mean absolute error and the other regions below 5. Motion is disabled for these comparisons.

To show the pressed color while native TextInput owns the mouse grab, export REditorPointer from base/inputs.slint. With Slint's unstable-winit-030 feature, call [editor_pointer::observe](host/editor_pointer.rs) from the window event filter before propagation. Pass the window global's set_primary_down setter through a closure. See [the Rust fixture](verify/text-lcd/editor-dpi.rs). Hosts without the adapter retain focus and text selection but may show the released color during a press. The test replays synthetic Winit and Slint input in order.

Use the [theme reference](docs/15-theme.md) for border radii, colors, font stacks, shadows, spacing, stroke widths, typography and the designer. Read semantic tokens in the current provider scope. Verify light and dark variants, forced colors, local overrides, direction, density and reduced motion. Keep label measurement and rendering on the same face and weight. Align thin strokes on physical pixel boundaries without changing logical hit targets. Inspect 100%, 125% and 150% separately.

Use the [locale adapter](docs/locale.md) once per window. Explicit properties override local context and application defaults. Keep the source text intact. Include mixed-script text, missing-family fallback, long labels, clipping, wrapping and RTL in visual checks. Preserve dedicated number, icon and monospace families.

### Field grid sizing

In a horizontal RField the first column reserves 33% of the field width even when the label is omitted. In a vertical field, omit the label to remove the row or use `label-slot: true` to reserve an empty label with its padding and optional required marker. Set `control-min-width: input.natural-width` for an RInput with the browser's intrinsic minimum width. The message and hint use the same track as the control. When it overflows, its leading edge stays anchored in both directions.

Run `node reference/field-grid.cjs` to compare 1,296 layouts against Chrome. The probe checks Field height and the positions and widths of the control, message, icon and hint. It covers intrinsic Input sizing, fixed minimums, empty and omitted labels, required markers, three sizes and six container widths.

### Field label activation

The label's top and bottom padding belongs to its activation area. The row gap and unused column space do not. Standalone RLabel uses zero `activation-padding` by default. RField supplies the padding for each size and orientation.

Run `node reference/field-hit.cjs` to compare 432 boundary clicks and 288 press, move and release sequences against Chrome. Run `node reference/field-clicks.cjs` and then `node reference/field-clicks.cjs --native --wrapped` to compare 224 clicks each on direct and nested controls. On Windows these latter two commands open their native test windows on a private desktop. The second command reuses the first capture in `.local/field-clicks/chrome.json`.

### Field descriptions and alerts

RField places validation text before the hint in the input description. The provider appends any local control description. The validation text has an assertive live region for error and warning states. Success and neutral messages remain available in the description without an alert. Use `message-alert` to override this behavior. Set `message-slot: true` for a present but empty slot. The hint stays outside the alert.

Set `show-validation-icon: false` to hide the glyph and remove its indentation. Supply a 12 px `validation-icon` image to replace the state glyph or display one in the neutral state. Override `validation-icon-color` to change its tint. An empty message slot with an icon occupies 12 px plus the row gap. Empty message and hint slots without content keep only the gap. Set `hint-slot: true` to reserve the empty hint slot.

Run `node reference/field-icons.cjs` to compare Field height, message height, leading padding, icon visibility and position, and hint offset against the React web light theme. The 1,296 cases cover three sizes, both directions and orientations, four validation states, three icon choices and omitted, empty or populated message and hint slots. This compares layout, not glyph pixels.

Use `validation-icon-path` for SVG path commands in a 12 × 12 view box. A nonempty path takes priority over `validation-icon`. The bundled error, warning and success icons use the paths in [Fluent System Icons](icons/README.md) to keep fractional positions at Windows display scales.

Run `pwsh -NoProfile -File verify/field-icons.ps1` for layout and pixel checks. The pixel test compares the locked React reference with native Winit and Skia Software on a private Windows desktop at 100%, 125%, 150%, 175% and 200%. Each scale covers nine themes, both text directions and seven variants. The RGB mean absolute error must be below 10 for every region. See `.local/field-icon-pixels/scores.json` for the 630 measurements. Variants 0–6 are error, warning, success, custom image, icon only, hidden and custom path.

Run `node reference/field-associations.cjs` to check 1,248 associations across 13 control types including SearchBox. The same run compares 120 dynamic Chrome accessibility tree snapshots with Slint properties for an Input, covering required state, descriptions, invalid state and alert priority. See `.local/field-associations/updates.json`. Native screen reader speech is outside this test.

On Windows, follow the association test with `python -I reference/field-uia.py`. It uses the local Slint viewer and comtypes on a private desktop. It replays the Chrome cases through UI Automation and checks the editor name, FullDescription, visible label count and live region priority. Results go to `.local/field-associations/windows.json`. UI Automation properties cannot establish whether a screen reader spoke the message.

### Custom form errors and submission

RInput and RSearchBox support `pattern` and `pattern-mismatch`. A nonempty expression enables full-value matching. Set `pattern-enabled: true;` to require an explicitly empty pattern. Empty values are handled by required. Invalid expressions are ignored. Read-only and disabled fields retain the mismatch flag but pass check-validity(). A custom error takes precedence over a pattern error.

Re-export RTextEditing from base/inputs.slint and install the matcher before the first validation. Without the callback, nonempty expressions are unchecked. Use application-defined patterns. In Node with Unicode sets support, assign `ui.RTextEditing.pattern_mismatch = require('./host/editing.cjs').patternMismatch`. For Rust, include [host/pattern.rs](host/pattern.rs) as module pattern and add `regress = "=0.12.0"` to the host dependencies. The Rust engine may differ from Chromium on advanced expressions.

```rust
let validator = std::cell::RefCell::new(pattern::PatternValidator::default());
ui.global::<RTextEditing>().on_pattern_mismatch(move |pattern, value| {
    validator.borrow_mut().mismatch(&pattern, &value)
});
```

Run `node reference/text-reset.cjs --patterns` for browser comparisons in five locales and `cargo test --locked --manifest-path verify/pattern/Cargo.toml` for the Rust matcher.

Run `node reference/pattern.cjs` to compare the Node and Rust matchers with Chrome’s native `input.validity.patternMismatch`. The matrix covers Unicode sets and properties, emoji, backreferences, lookarounds, invalid escapes and empty values. The Rust adapter enables both Unicode checks and Unicode sets because regress exposes them as separate flags. Browser expressions use the single `v` flag.

Set `custom-validity` on RInput, RTextArea or RSearchBox to a nonempty message to set a custom error. Clear it with an empty string. Edits and `reset-form()` preserve that message. Read `custom-error` and `valid` for the stored constraint state. For disabled and read-only fields, `will-validate` is false and `active-custom-message` is empty. The stored error becomes active again when the field becomes editable. A short user edit can still make a disabled or read-only single-line field report `valid: false` even though the field passes `check-validity()`. Chrome suppresses this length error on a disabled or read-only Textarea.

Call `check-validity()` to test a field. Each failed check invokes `validation-failed` once. Fields excluded from validation pass the check. For a single-field form, handle `submitted(value)` on RInput or RSearchBox for a valid Enter submission. RInput's `accepted` callback is an editor event and does not imply successful validation. A host handling multiple fields must check the other fields before submitting. The visual `invalid` flag remains independent of constraint validation.

Run `node reference/text-reset.cjs --validity` for Chrome and Slint comparisons of custom errors, checks, reset, editability, Enter submission and event order. Read `validation-message` to display the active error in RField. Custom messages take precedence over required and minimum-length errors. Disabled and read-only controls expose an empty message. The control's `lang` selects the generated text, defaulting to the application language and then the system language. Unknown languages use English. Chrome uses the browser UI locale, so the comparison launches a separate browser for each locale.

Run `node reference/text-reset.cjs --messages` to compare en-US, zh-CN, zh-TW, ja-JP and ko-KR. Open `./gallery.ps1 validation` and enter one character, several characters or `admin` to exercise length errors, success and a custom error. The example uses inline messages. Browser-native validation popups are outside this comparison.

### Editor length limits

Set `min-length` to validate nonempty user edits. Read `too-short` separately from `value-missing`. Initial and programmatically replaced values do not trigger this error. Read-only or disabled fields suppress it. On form reset call `reset-form()` without changing the value. Chrome clears the edit flag on Input and SearchBox but keeps it on Textarea. SearchBox suppresses submission for a short query. Use `ui.RTextEditing.utf16_length = require('./host/editing.cjs').utf16Length` in Node or the Rust callback below for UTF-16 validation. The fallback uses Slint character counts. Run `node reference/text-reset.cjs --minimum` to compare changes in minimum length, editability, Unicode values and form resets.

Set `max-length` on RInput, RTextArea or RSearchBox. The default is -1 (unlimited). Zero blocks insertion. Host values may exceed the limit. For browser counting and partial insertion, re-export `RTextEditing` and `RLimitedEdit` from `base/inputs.slint`. Include [host/limits.rs](host/limits.rs) as the Rust module `limits` and install the callback below. In Node assign `ui.RTextEditing.limit_edit = require('./host/editing.cjs').limitEdit`. Without an adapter, Slint only rejects edits that increase its character count beyond the limit. It cannot truncate a multi-character insertion or count UTF-16 surrogate pairs accurately on its own.

RInput, RTextArea and RSearchBox expose `set-selection-offsets(anchor,focus)`, `selection-start-byte()`, `selection-end-byte()` and `selection-backward()`. Supply UTF-8 byte offsets at character boundaries. The selection endpoints are ordered, even when focus precedes the anchor. RSearchBox also forwards copy, cut, paste, undo and redo. Run `node reference/text-reset.cjs --ranges` and repeat with `--keys` to compare replacement, caret, direction and change events against Chromium.

Single-line fields start with the caret at the end of the initial value. Textareas start at the beginning. Tab navigation selects the single-line value, while a textarea retains its prior range and direction. Run `node reference/text-reset.cjs --caret` for initial values, controlled updates and keyboard navigation. Run `node reference/text-reset.cjs --caret-ranges` for forward and backward selections across focus changes.

Use `form-value` for the editor value and form data. A controlled `value` remains bound to the host string. Single-line fields strip CR and LF from assigned values. RTextArea converts CRLF and lone CR to LF. Run `node reference/text-reset.cjs --lines` for initialization, required validation, controlled updates and resets.

For a bulk text commit, pass the original string to `RTextEditing.commit-source` and dispatch the result of `RTextEditing.normalize-commit(raw,multiline)`. Single-line commits turn breaks into spaces. Clear commit-source immediately after dispatch. Install `on_commit_advance(|value, caret, source| limits::commit_advance(value.as_str(), caret, source.as_str()))` on the Rust global or assign `ui.RTextEditing.commit_advance = require('./host/editing.cjs').commitAdvance` in Node. This preserves Chromium’s original UTF-16 commit length when a CRLF pair becomes one character. Run `node reference/text-reset.cjs --insert-lines` to compare committed text and subsequent typing.

While dispatching a committed text event, set `RTextEditing.committing-text` to true and restore it afterwards. Chrome moves the caret to the end when the length limit truncates or rejects a text commit. Keep it false for regular keys. Compare with `node reference/text-reset.cjs --keys` and `node reference/text-reset.cjs --limits`. These use Chromium character events and insertText respectively for Chinese and emoji, with a bulk insertText in both. The harness simulates the host commit flag. It does not drive an OS input method.

```rust
ui.global::<RTextEditing>().on_utf16_length(|s| limits::utf16_length(&s));
ui.global::<RTextEditing>().on_limit_edit(|old, next, caret, max, start| {
    match limits::limit_edit(&old, &next, caret, max, start) {
        Some((text, caret)) => RLimitedEdit { clipped: true, text: text.into(), caret },
        None => RLimitedEdit::default(),
    }
});
```


## Nested portals

In a .slint.in template, place RPortal inside another RPortal to open a second layer outside the first layer’s clip. The nearest RPortalMountNodeProvider supplies the default target. An explicit mount-node changes only that portal. Choose named targets outside the moved layers in the same component. Use `mount-node: root.move-right ? other : host;` on RPortal or RPortalMountNodeProvider. Chain conditions on the fallback side and use root for the window. Routes resolving to the same target retain local state. Switching targets remounts the layer and resets local state. Keep persistent values on the logical owner. Set show-moving-panel in the Portal Gallery and click Move to switch hosts. With no provider the target is the component root. [Portal Gallery](gallery/only-portal.slint.in) shows a nested explicit target.

Place if and for on RPortal or its enclosing containers. The compiler preserves outer conditions, model items and indices in lexical order. Use root properties and loop variables in expressions that move with the portal. References to a local sibling in a different repeater instance cannot cross the mount boundary. The portal test replays 72 React clicks for each of two structures, alternating conditions and repeaters on portal layers and on ordinary containers. Handwritten .slint files need explicit placement. Full DOM virtual-parent bubbling remains unsupported.

For button activations, declare `capture-click(id)` or `bubble-click(id)` on RPortalMountNodeProvider in a .slint.in template. Capture runs from the outer logical provider inward. Returning true stops propagation before activation. After activation, bubbling visits providers in reverse order until a handler returns true. Set `stop-click-propagation` on a button to keep its action local. The physical mount container receives no logical click.

With disabled-focusable, Button, ToggleButton, CompoundButton, MenuButton and both SplitButton actions forward clicks to ancestors without activating, toggling or opening a menu. A mouse click, each Enter keydown and a single Space release dispatch the event. Losing focus cancels a pending Space release. The same rules apply when enabled is false.

A disabled button link suppresses the entire click. Disabled anchors and spans still propagate pointer clicks to ancestors without activation. With disabled-focusable, all three kinds propagate pointer clicks but suppress keyboard activation.

The compiler connects RLink, RFluentButton, RToggleButton, RCompoundButton, RMenuButton and both RSplitButton actions declared in the moved body. Set `click-id` and the split button’s `menu-click-id` for stable identifiers. They default to the accessible labels. The Gallery’s Move button exposes the last sequence through `route`. The portal test compares pointer, Enter and Space activation with React, including disabled buttons. A TouchArea declared inside the portal also participates, even without a clicked handler. Its click-id defaults to its element name or an empty string for anonymous areas. An early return from clicked ends the target handler. Set stop-click-propagation to prevent bubbling. Releasing outside the hit area cancels the click. The same 407 React event traces run against direct targets and targets nested in a local component inside an imported template. Build the entry with tools/provider.cjs so it can follow .slint.in imports and connect callbacks per instance. A sibling instance outside the portal keeps its own target handler without invoking the portal listeners. A handwritten .slint component can declare or inherit the two callbacks below. Forward capture before activation and bubble after activation. A true capture result cancels the action. The build watches these declarations and respects import aliases without rewriting the file. The build follows local inheritance, imported base components, and named re-exports across relative .slint paths. Direct targets, template wrappers, handwritten components and re-exported subclasses each run the same 407 React traces. Removing either callback disconnects the generated handlers on rebuild.

```slint
export component ActionTile inherits Rectangle {
    callback route-capture(string) -> bool;
    callback route-bubble(string);
    callback activate();
    TouchArea {
        clicked => {
            if root.route-capture("tile") { return; }
            root.activate();
            root.route-bubble("tile");
        }
    }
}
```
These hooks do not intercept raw pointer events.

For a layer owned by a child component, put an anonymous RPortal directly inside the child definition and set `mount-node: @outer;`. Give the child instance a name in the parent template and place it inside RPortalMountNodeProvider. The provider can switch destinations. Without a provider the layer mounts at the parent component root. The [Gallery example](gallery/only-portal.slint.in) uses MovingPanel inside PanelContainer.

To forward the layer through additional components, wrap each named child instance in RPortalMountNodeProvider with `mount-node: @outer;`. The compiler generates read-only aliases for referenced properties and forwards callbacks to the original owner. A nearer provider with a concrete destination stops forwarding. Run `node reference/portal.cjs` then `node reference/portal-input.cjs` to compare one and three boundaries with the same React click traces.

Keep the owner instance outside conditions and repeaters. Put visibility conditions on the child’s portal instead. Use `root.property` and `root.callback()` for the child’s public interface. Private members and local sibling IDs are outside the receiving scope. When using separate files, compile the .slint.in templates together through tools/provider.cjs. The parent must import RPortal and the names used in the moved body. The compiler resolves the owner’s theme and reading direction before moving the layer.

Dynamic provider routing follows a React PortalMountNodeProvider keyed by destination. In React 9.75.0 an unkeyed provider can leave the previous layer visible without click handling after a target change. The test stores that trace separately in .local/portal/unkeyed-provider.json. The 144 dynamic clicks compare direct mountNode changes and keyed providers. Run `node tools/provider.cjs gallery/only-portal.slint.in --check` and `pwsh -File verify/portal.ps1` to check generation, pointer routing and rendered regions.

## Component contracts

| Family | Required behavior and verification |
|---|---|
| Buttons, links and toggles | Check rest, hover, press, keyboard focus, disabled and focusable-disabled states. Activate once. Pointer focus must not create a persistent keyboard ring. |
| Input, Textarea, Field and SearchBox | Preserve selection, IME, clipboard, undo, validation, required markers, placeholder and accessible descriptions. Test controlled and uncontrolled values. |
| SpinButton, Slider, Rating and color controls | Respect bounds, step, orientation, direction and disabled state. Separate live input from final commitment wherever the upstream API distinguishes them. |
| Select, Dropdown, Combobox, Listbox and tags | Preserve option identity, filtering, keyboard navigation, clear actions, disabled items and focus restoration. Check form submission independently. |
| Typography, Avatar, Persona and badges | Verify truncation, mixed scripts, fallback media, status and overlap. Use stable identifiers for avatar colors. |
| Tabs, accordion, breadcrumbs, navigation and toolbar | Keep logical order independent of physical direction. Verify roving focus, overflow, controlled selection and keyboard entry. |
| Menu, popover, tooltip, drawer and dialog | Check anchoring, flipping, clipping, dismissal, nested overlays, focus return and modal boundaries. Keep native rendering surfaces isolated from overlay input. |
| Progress, spinner, skeleton, messages and toast | Check timing, delayed visibility, animation policy, announcements and dismissal. Preserve accessible names while busy. |
| Cards, carousel, lists and trees | Use stable item keys. Exercise selection, expansion, grouped actions, filtering, disabled rows and focus after removal. |
| Table and DataGrid | Preserve column order, sorting, selection, resizing and row identity. Test header and cell semantics independently of pixels. |

For each component document its Slint import, input/output properties, callbacks, default state and host responsibilities. Use explicit binding for controlled state and notify the host without overwriting it. Keep form serialization, display text, accessibility names and stable IDs separate. A listing or generated declaration does not count as a working component.

## Button icon slots

Set `icon-slot: true` on RFluentButton to host a visual child instead of a static icon. The slot is 20 px for small and medium buttons and 24 px for large buttons. It centers the child without changing its intrinsic dimensions. Give RSpinner a width and height of self.diameter and choose its size explicitly when the default 32 px ring would overflow. Use icon-after for trailing placement. The placement follows rtl. Set aria-label on icon-only buttons. See `./gallery.ps1 button-spinner` and run `node reference/button-spinner.cjs` for the React geometry comparison.

RSplitButton uses the same icon slot on the primary action. RTL mirrors the two regions and their shared border while Tab still reaches the primary action first. The menu button uses the primary accessible name unless menu-label is set. Bind menu-trigger to true when attaching a menu to enable ArrowDown on the menu button. Bind expanded to the popup state and call restore-focus on dismissal. Run `python -I reference/split-button.py` for React layout and native input checks.

Use action-visible and menu-visible to omit either side of a split button. Each side inherits enabled and disabled-focusable until overridden by action-enabled, menu-enabled, action-disabled-focusable or menu-disabled-focusable. A focusable disabled side remains in the Tab sequence without firing its action. Use menu-icon to replace the chevron or menu-icon-visible to remove it. Supply menu-label when the primary action is absent. In the button-spinner Gallery, cycle the split button variants with the bottom selector.

## CompoundButton

With a fixed width, RFluentButton wraps the label inside the space left by the padding, icon and menu arrow. Set `height: self.preferred-height;` to accommodate extra lines. Run `python -I reference/compound-button.py --plain` to compare 120 layouts against React Button at 100%, 125% and 150% scaling, including both reading directions and icon positions.

RMenuButton keeps its main icon before the label and the chevron after it in reading order, even when icon-after is set. The label uses the minimum word width reported by the renderer. Run `python -I reference/compound-button.py --menu` to check the icon position, accessible name and complete button image against React MenuButton.

Without a label, RMenuButton shows the supplied icon or falls back to the chevron. Set aria-label to name the action. In a layout the width stays at 24, 32 or 40 logical pixels for small, medium or large. An explicit Slint width overrides layout constraints. In the menu-choice Gallery set icon-only to true and toggle show-more-icon to compare both slots. Run `python -I reference/compound-button.py --menu-slots` to verify constrained layouts and hidden chevrons.

RFluentButton and RToggleButton constrain icon-only layout widths to 24, 32 and 40 logical pixels. Bind custom icon colors to icon-ink and provide an aria-label. RToggleButton maps React isAccessible to is-accessible. Enable it for a brand background when checked and an inner stroke on primary buttons. This switch affects styling only. In the buttons Gallery set initial-check and is-accessible to true. Run `python -I reference/compound-button.py` separately with `--icons`, `--toggle-icons` and `--accessible-icons`. Append `--disabled` to check disabled colors.

RCompoundButton uses label for the primary text and description for secondary content. The accessible name includes both lines by default. Override aria-label for an icon-only action and use aria-description for supplemental information. Set a width and bind height to self.preferred-height to wrap either line. The default icon slot is 40 px with a 12 px gap before the text. Use `./gallery.ps1 compound-button` to switch direction, icon placement and disabled state. Run `python -I reference/compound-button.py` for logical geometry and accessible names at 100% and native screenshot comparisons at 100%, 125% and 150%. Each of the 120 cases per scale must stay within one physical pixel of the React bounds and below 10 mean absolute RGB error on a 0–255 scale.

## Spinner

RSpinner keeps its progress role during delay. The visible label supplies the accessible name once shown. Set `aria-label` for a fallback while waiting or when no label is provided. An explicit `accessible-name` overrides both sources. Use `description` for additional context. Set `spinner-visible: false` to remove the ring and the gap while retaining the label. The selected size still determines typography.

Run `node reference/spinner-delay.cjs` to compare four placements, delayed visibility and optional rings. Run `python -I reference/skeleton-uia.py` on Windows to compare name changes, removal and remounting with React.

## Skeleton

In provider templates, RSkeletonItem inherits size, shape, animation and translucency from the nearest skeleton group, including through static wrappers. A nested RSkeleton inherits animation and translucency but starts with a 16 px rectangle unless configured. RSkeletonContextProvider starts a new scope. Explicit context and item properties take priority. For plain Slint, bind context to the parent settings directly. Use `node reference/skeleton-context.cjs` to compare live styles against React. Run `./gallery.ps1 skeleton` to preview the three shapes at 20 sizes.

RSkeleton defaults to `busy: true`. Set busy to false when the loading region remains mounted after completion. The optional Windows adapter maps this flag to the UI Automation AriaProperties busy state and consumes the internal ID. The stock Slint backend exposes the progress indicator role and label without a separate busy state. With comtypes installed, run `python -I reference/skeleton-uia.py` to toggle the state on a private desktop and compare it against React. Speech output requires a separate screen reader check.

## ProgressBar

In provider templates, omitting value selects indeterminate progress. A numeric zero is determinate. For hand-written Slint without the compiler, set indeterminate explicitly. Set indeterminate-motion to false to keep the gradient stationary at the inline start, or at full width in reduced motion mode. An enclosing RField supplies the label, validation tone and description through static wrappers. A local tone or label wins. The field message and hint precede any local description. Run `node reference/progress-context.cjs` to compare these bindings with React.

The optional Windows adapter exposes a read-only RangeValue pattern for determinate progress. Indeterminate progress has neither RangeValue nor an empty text Value pattern. Run `python -I reference/skeleton-uia.py` to compare seven live transitions with React, including invalid maxima, clamped values, fractions and restoration of the range. The test also checks FullDescription.

## Space key and focus changes

Cancel pending Space activation immediately on focus loss, including when focus returns during the same event turn. Run `node reference/space-focus.cjs` for Button, BreadcrumbButton, AccordionHeader, Radio, RadioGroup, ToolbarButton, Toolbar and both Card variants. Run `node reference/radio-entry.cjs --hold` to replay eight 257-option traces before indexing finishes. Keep both Space edges in the navigation queue. A change of focused option cancels the pending activation so release cannot select the new option a second time. A click-only Card does not translate Enter or Space into clicks. A selectable Card preserves the hidden checkbox event sequence. Run `node reference/switch-events.cjs` for 432 Switch states and repeat with `--checkbox` for 324 Checkbox states. Call reset-form() on RSwitch and RCheckBox when the host resets the form. Controlled values stay with the host. Resetting an uncontrolled input restores default-checked silently. If the next click returns to the last observed value, the input changes without another change callback. RCheckBox.mixed describes the indicator and indeterminate exposes the native input flag. A controlled mixed checkbox can keep its icon after a click clears the flag. The form checks include focus, submission, validity, repeated resets and callback order.

Run `node reference/radio-entry.cjs --rating-hold` for 448 Rating checkpoints. The 16 traces cover whole and half steps, initial values of zero and three, both writing directions and both control modes. Compare focused score, submitted value and the complete change sequence after each event. Moving away and back, including during the same event turn, cancels a pending Space press. Repeated keydown events followed by one release produce at most one change.

## TabList keyboard activation

Space selects once on release. Repeated keydown events do not select again. Moving focus to another tab cancels the pending Space activation. Enter selects on each keydown. Keep stable unique values across reorders so queued keys follow the logical tab.

Run `pwsh -NoProfile -File verify/tab-replace.ps1` to capture 16 React sequences of 41 steps each and replay 2,144 Slint checkpoints. Use `-Replay` with the current capture. The suite compares focus, selection and event order for controlled and uncontrolled lists, automatic and manual selection, both orientations and writing directions, array replacements and in-place edits. Immediate input cases combine edits and queued actions before checking the result.

## Table and DataGrid

Bind columns and rows to RTable. Each TableRecord contains cells in logical column order. A TableValue carries text, description, media and primary styling. The sort callback reports column and direction. The host owns ordering and locale-aware comparison. In controlled mode the host also supplies sorted-column and direction.

Use standards-mode HTML in the React reference. Both HTML and flex tables inherit Body1 at 14 px with a 20 px line height. Extra-small text uses 12 px with the inherited line height. Medium and small rows have minimum content heights of 44 and 34 px plus the separator. Check the 37 px small row with a subtitle. Quirks mode resets native table metrics and invalidates this comparison.

Supply aria-label on RTable or RFluentDataGrid. TableRecord.selection-label names the row selector and falls back to the record ID. Localize select-label on the header. Single-selection headers reserve space without a select-all button. Mixed checkbox state must remain distinct from unchecked. Preserve source order while mirroring RTL cell positions.

The Windows adapter generated by tools/windows-lcd.py maps Slint role hints to AccessKit table, grid, row, column header and cell roles. Without that adapter a host may expose groups. Sortable headers contain a separate button and publish direction. Grid rows aggregate cell names. The optional Windows verification patch exposes Grid, GridItem, Table and TableItem for unit-span cells and column headers. Valid unmounted rows return UIA_E_ELEMENTNOTAVAILABLE. Selection enumerates mounted selected rows. Bind RVirtualDataGrid.selected-indices to unique zero-based indices of selected records in the current sorted and filtered model. Update the indices together with record.selected. The grid then exposes one lightweight offscreen row per selected index outside the viewport, without mounting cells. Its name uses selection-label, first cell text or record ID in that order. Without this binding only visible selections are reported. SelectionItem tests cover row and selector cell actions, scrolling and offscreen removal in both directions. The Windows x64 verification also adds a visible row to an offscreen selection and removes each independently. Run `pwsh -NoProfile -File verify/table-uia.ps1 -Replay` with cached reference captures. Each fresh dev process selects and clears 100, 1000 or 5000 rows twice. Files `.local/table-uia/selection-memory-*.json` record baseline working set and private commit in MiB, then elapsed milliseconds and both memory counters for each operation. Timing includes UIA polling and selection enumeration. After a third select-all, exclusive_ms measures SelectionItem.Select on the last offscreen row through confirmation of its logical position. The optional Windows adapter sends one replacement request to a multi-select RVirtualDataGrid. Keep selected-count in sync and handle both select-all(false) and select-row(id,true) in order. The control captures the row ID before clearing and skips redundant changes when that row alone is selected. The model publishes a batch reset for bulk changes. Offscreen accessibility storage grows with the number of selected rows. These checks exclude row headers and spoken output.

### Stable DataGrid selection

Include [host/table_selection.rs](host/table_selection.rs) in the application as a Rust module. Create a `TableSelection` once with `Mode::Single` or `Mode::Multiple`. Use `set_rows` on model changes with all selectable IDs in model order, including offscreen records. Use stable, unique string IDs. Supply initial or externally controlled keys through `set_selected`.

Map `select-row(id, true)` to `Action::Select` and false to `Action::Deselect`. Use `Action::ToggleAll` for the header and `Action::Clear` for explicit clearing. Call `apply` for local state. For controlled state, publish the ordered IDs from `propose` and call `set_selected` only when the owner supplies its next state. Repeated selection in single mode keeps the row selected. A removed row retains its key until explicitly cleared. Select-all adds missing current IDs in order. Toggling a full selection clears all keys, including absent ones.

Bind each TableRecord's selected flag from `contains`. Supply `selected-count`, `selectable-count` and `first-selected-present` from the matching Rust methods to RFluentDataGrid or RVirtualDataGrid. Only current IDs contribute to counts. Keep this model outside recycled rows. The host owns the bindings and refreshes records on changes.

Run `pwsh -NoProfile -File verify/grid-selection.ps1` for 710 snapshots against React useTableSelection. It compares Rust ID order, membership, callback payloads and Slint context flags. Results are in `.local/grid-selection.json`.

The same command runs [the native input probe](verify/text-lcd/grid-pointer.rs) against both RFluentDataGrid and RVirtualDataGrid on a private Windows desktop. It replays the React cell coordinates, Space key events and row changes. The 552 snapshots compare selected IDs in the bound Slint records, header state, event counts and ordered change payloads. A checked radio ignores Space after a pointer click. Clicking the empty single-select header releases grid focus. Results are in `.local/grid-pointer/results.json`.

For RVirtualDataGrid, bind `selected-indices` to the zero-based positions returned by `selected_indices()`. Refresh the projection after selection or model changes. Scrolling alone does not require rebuilding the index. If the model includes nonselectable rows, use `set_indexed_rows` with selectable (model index, ID) pairs in increasing index order. This preserves gaps. A filtered model must use its own displayed indices.

The same script runs 300 additional comparisons with a 256-row React DataGrid in a clipped scrolling body and the native virtual grid. It compares the first visible row, selected positions, bound row flags, header and event payloads after programmatic scrolling, pointer clicks, reversal, filtering and restoration. The native probe allows at most 11 instantiated body rows at its 260 px window height. See `.local/grid-scroll/results.json`. Separate Rust tests exercise sparse selection over 100,000 IDs and dense selection with nonselectable gaps. These tests do not measure rendering time or simulate touch inertia.

### Virtual grid rendering with large selections

When using the Windows AccessKit adapter prepared by `tools/windows-lcd.py`, enable `defer-selection-nodes: true` on RVirtualDataGrid. Keep binding `selected-indices`. The adapter requests the offscreen selection nodes before enumerating the grid's first accessible children. Once requested, those nodes remain available for the grid's lifetime. Leave the option off with the stock viewer and other backends. Without the adapter, enabling it would hide offscreen selection from accessibility clients.

Run `pwsh -NoProfile -File verify/grid-render.ps1` on Windows with comtypes installed. The dev build measures a 640 × 400 grid with three columns at 100% scale. Each process uses an on-demand model, two warmup snapshots and 32 sampled jumps. The timer runs through Skia snapshot completion, excluding display presentation and hashing. CSV files in `.local/grid-render` record private bytes, working set, model reads and body hashes. The memory figures exclude application-owned record storage. The benchmark compares eager and deferred modes before an accessibility client connects. A separate Windows UI Automation test queries 256 selected records. The optional Windows adapter returns selections in model order across viewport changes. The test checks every selected name after scrolling and after removing an offscreen record from the selection and reversing the model. It then selects one offscreen row exclusively and scrolls it into view. Visible row names combine the selection cell and data cells. Offscreen proxies use the selection label, first cell text or record ID. Each proxy binds a compact record of its label, selection and enabled state independently of viewport position. With UI Automation active and 256 rows selected, each of four jumps in the 640 × 400 fixture must read at most 14 model rows. The test changes an offscreen label and disabled state in place and checks both before and after restoration. This bound covers row fetches only. Enumeration still visits the selected nodes. With ordered indices the adapter rotates the viewport and earlier offscreen rows in the result buffer in linear time. Arbitrary input order can require a separate sort. The test checks 128 sparse indices supplied in reverse order, then measures nine warm GetCurrentSelection calls on another grid with 4,096 selected rows. The median includes COM marshaling and excludes subsequent name checks. Large selections still incur per-item costs after accessibility activation.

### Reproduce table checks

Use Chrome, Python with NumPy and Pillow, PowerShell 7 and the local viewer. UI Automation also needs Rust and comtypes installed under .local/announce/python. Run one command at a time. The interactive harness captures the React reference and runs Slint on a private Windows desktop. Use --replay only when the reference version, data and scenario are unchanged.

```powershell
python -X utf8 reference/table-static.py
python -X utf8 reference/table-interactive.py --provider
python -X utf8 reference/table-interactive.py --suite table-actions
python -X utf8 reference/table-interactive.py --suite table-select
python -X utf8 reference/table-interactive.py --suite table-combined
python -X utf8 reference/table-interactive.py --suite table-resize
pwsh -NoProfile -File verify/table-uia.ps1
```

Inspect .local/<suite>/scores.csv. The provider suite includes the 48 standard frames. Count them only once. Extended themes cover initial frames, while web light and dark cover keyboard sorting. For each measured region require RGB mean absolute error below 10. The accessibility suite compares 30 sorting states and 62 selection states with Chrome's accessibility tree. These checks do not establish parity at every DPI.

### Virtual DataGrid

Import RVirtualDataGrid from base/virtual-grid.slint for a bounded row window. Supply stable row IDs and a viewport height. Keep the sum of column widths within the viewport. For mixed heights, description-prefix[i] is the number of records with a description before i. Supply rows.length + 1 entries, including the final total. Update the prefix with the rows. Use scroll-to with a zero-based source index. The default overscan is two rows per edge.

The Windows adapter publishes the full logical count including the header. UI Automation reports the header at position 1 and source row i at position i + 2. Only rows intersecting the viewport are exposed. The last visible pixel belongs to the row above an exact bottom boundary. A recycled row keeps the source index for selection and focus delegation. The grid forwards language, font context and select-label to the header and body.

Run `python -X utf8 reference/grid-window.py` for 108 reference frames and 18 mixed-height input scenarios on a private desktop. Run `pwsh -NoProfile -File verify/table-uia.ps1` for an additional 16 virtual grid states in both directions. The test checks the logical cursor, row names, position, total size and radio selection after scrolling and recycling. Background windows do not establish physical keyboard focus or actual screen reader speech.

## Select keyboard behavior

A closed RSelect moves three positions on PageUp or PageDown and skips disabled targets in the same direction. Navigation preserves the typed sequence until blur or one second of inactivity. Repeating a letter cycles matches. A different character continues the full prefix including repeated letters. `searching` reports an ongoing batched lookup.

Set `SelectOption.label` to the final display string. When importing HTML option child text, use [option_label](host/option_label.rs) or [optionLabel](host/option-label.cjs) once per model update. They collapse HTML whitespace and preserve nonbreaking spaces. Leave explicit labels and submission values unchanged. RSelect uses the same label for display, accessibility and keyboard search.

Run `node reference/select-form.cjs` to compare 1,150 snapshots across 332 React and Slint cases covering selection, option text, validation, form entries, callback history and focus during keyboard input, including Tab and Shift+Tab. Native input runs on a private Windows desktop.

In Chrome, after ArrowDown highlights an option in the open list, Enter, Escape, Alt+ArrowUp, Alt+ArrowDown, Tab and Shift+Tab commit it and keep focus on the select. Space and F4 leave the list open. Left and Right preserve the highlight. PageUp and PageDown move by the visible row count minus one (19 by default), counting group headings and skipping disabled targets. A subsequent Tab or Shift+Tab on the closed select moves focus.

Call `RSelect.reset()` on form reset. It closes the popup and clears typeahead without emitting `selection-changed`. Uncontrolled selects restore the mounted default option or automatically select the first enabled option if the default is absent or removed. Supply initial properties in the creation event turn. For value control, reset follows native form selection until a change reapplies the controlled value. Call `synchronize-value()` when the host renders again with an unchanged value. For index control, reset the index in the host. Dynamic list comparisons use positional React option keys.

For value control set `controlled: true;` and bind `controlled-value`. Set `has-controlled-value: true;` if the value can be an empty string. Leave the input index unbound in this mode. Replacing options resolves the first match again, falling back to the first option without its own disabled flag until the value returns. Disabled options and options in disabled groups are omitted from submission. `resolving` remains true during batched lookup. An uncontrolled `default-value` applies only on mount, even if the initial list is empty.

Run `pwsh -NoProfile -File verify/select.ps1` and `pwsh -NoProfile -File verify/select-group.ps1` for popup input, scroll position, cancellation and focus restoration. Both use a private desktop by default. The 456 React comparison regions cover the closed field, text and icon. Popup screenshots check native layout independently of the browser's system menu.

The grouped popup measures the rendered column, capped by visible-rows. Each contiguous group run adds one heading. Unused group definitions add no height. The grouped test checks twelve frames across light and dark themes and both text directions.

## Toast lifecycle

`dismiss(id)` removes a visible toast and leaves queued items alone. `dismiss-all()` also clears the queue. Both emit `unmounted` for visible items without emitting `dismissed`. Trigger actions, Delete and timeout use `close(id)`, which emits `dismissed` first. Escape uses `close-visible()` and allows waiting items to fill the vacated slots.

Run `node reference/toaster-status.cjs` to compare React callback traces. The native replay runs on a private desktop with motion disabled and with reduced motion enabled. It covers one or two visible bottom-end notifications, promotion and dispatch after clearing.

Run `node reference/toaster-status.cjs --positions` for 38 full-motion checkpoints across six positions and a mixed stack of seven notifications. Escape sends dismissal events in arrival order. Bulk unmounts follow bottom, bottom-start, bottom-end, top-start, top-end and top, newest first within each top stack and oldest first within each bottom stack. The test compares event order and visible membership, excluding frame-by-frame motion.

`RToaster.priority` defaults to zero. `dispatch(data)` inherits it and `enqueue(data,position,priority,lifetime)` overrides it. Waiting notifications use ascending numeric priority, including negative and fractional values, with arrival order breaking ties. Once an exit starts, a new dispatch can occupy the vacated slot. Each unmount reserves a slot for at most one waiting item, even if other exits are still running. Run `node reference/toaster-priority.cjs` to compare React and Slint display order and the full sequence of queued, visible and unmounted events for normal queues and arrivals during exit.

React 9.75.0 CollapseDelayed starts its exit at full height and opacity even during entry. Early dismissal can therefore produce a visible jump. Run `pwsh -NoProfile -File verify/toaster-motion.ps1 -Interrupted` to sample interruptions at 100, 300 and 450 ms. Each case compares the frame before dismissal and nine exit samples, covering 60 regions across the toast and its neighbor. Add `-Replay` to reuse React captures.

Run `node reference/toaster-retention.cjs` on a private Windows desktop. With motion disabled and announcements handled externally, the test keeps one toast open while adding and closing 128 transient notifications in each of the top and bottom stacks. After collection only the pinned entry should remain. The probe also checks a 48-item queue, stale IDs, focus and immediate redispatch after clearing. RSS in `.local/toaster-retention.log` includes Node, Slint and the renderer. It cannot measure an individual control in isolation.

Run `node reference/toaster-retention.cjs --clocks` to compare active countdown times for top and bottom stacks in React and Slint. Removing an earlier notification preserves the timer. Paused time is excluded. Updates restart the countdown even when the timeout is unchanged. An update while paused starts a fresh countdown on resume. For a 700 ms timeout each sample must fall within 640–850 ms and paired results must differ by at most 100 ms. See `.local/toaster-clocks.log`.

Bind `RToaster.window-active` to host activation. The default `ToastData.blur-policy` is `ToastBlurPolicy.inherit`, which follows `pause-on-window-blur`. Override it per notification with `pause` or `ignore`. React 9.75.0 pauses on hover even with `pauseOnHover=false`. Mouse leave or window focus with blur handling enabled resumes a transient pause. A manual pause requires `pause(id,false)`, which also clears any transient pause.

Run `node reference/toaster-retention.cjs --pauses` for 12 scenarios. Chrome uses pointer input and synthetic window events. Slint uses pointer events and the host activation property on a private desktop. Paired durations must differ by at most 100 ms.

## Toast announcements

`RToaster` emits `announce(text,urgent)` on display and visible updates. Text follows the title, trigger, body, subtitle and footer actions in DOM order. Focus within the same position suppresses new announcements. Information defaults to polite. Success, warning and error default to assertive. Override with `ToastData.politeness`. Built-in live regions hold each message for 500 ms, suppress duplicates of the current message and deliver waiting assertive messages first, preserving order within each priority. Set `external-announcer: true` when the host handles announcements.

Run `node reference/toaster-announce.cjs` to compare React callbacks and independently verify native queue promotion, content updates and priority. This does not test screen reader speech.

## Verification and release

Run the following from the repository root. The reference dashboard maps upstream exports to entry points and shows declared properties. It is an inventory, not a release gate by itself.

```powershell
pwsh -NoProfile -File tools/check-encoding.ps1
pwsh -NoProfile -File tools/check-boundary.ps1
node reference/dashboard.cjs
node reference/theme.cjs --check
node reference/provider.cjs
node reference/locale-provider.cjs
node reference/check-gallery.cjs
cargo test --locked
```

Compare actual output and input traces against the pinned reference. Report rendering differences separately from geometry, content, state transitions and event order. Preserve failed evidence and record limitations. A release requires per-component API, interaction, accessibility, visual and performance evidence, reproducible builds, accurate package contents and retained licenses. Do not label the alpha as 1.0 or claim complete coverage from a passing Gallery compilation.

## Persona avatar states

### Initials from a display name

For RAvatar and RPersona, the provider compiler derives initials from a literal name and updates the result when the size or text direction changes. An explicit initials value wins, including the empty string for an icon. A photo takes precedence. A size of 16 or less requests the first initial only.

For runtime names, re-export `RAvatarDefaults` from `base/avatar.slint` in the window module. Install the callback once per window before the first render. With the current source checkout and a path dependency on Rufluent, use `rufluent::install_avatar_defaults!(ui.global::<RAvatarDefaults>());` with the Slint ComponentHandle trait in scope. Hosts using the published alpha helper can register `on_initials` directly. Without a callback or compiler-generated initials, a raw Slint window falls back to its avatar icon. Group items default to colorful avatars. The provider derives initials and palette slots for literal person and members records. Runtime records use the same window callbacks. Explicit initials and tones take precedence. For dynamic records, set hide-initials to suppress letters or has-color-id to use an empty color ID. An overflow-label overrides the name in the overflow list.

Run `python -X utf8 reference/avatar-members.py` for 378 React and Slint comparisons at 100%, 125% and 150% scale. The Windows probe uses the local text-lcd build, dispatches native scale changes and verifies each physical snapshot size against Chromium. The test covers spread, stack and pie layouts, two directions, three sizes and seven themes. Each group crop must have mean absolute RGB channel error below 10 on a 0–255 scale. See `.local/avatar-members/scores.json` for individual results.

The avatar group follows Fluent React 9.75.0 partitioning. With max-inline set to 1, the upstream slice starts at zero and all members stay inline. Use 2 or more for a bounded group with an overflow button. On RAvatarGroupPopover, count controls the displayed number only. The list uses the supplied members up to member-limit. Escape closes the list and restores trigger focus. Run `node reference/avatar-overflow.cjs` for the React partition and counter comparisons. The native avatar-members probe also checks list updates, focus restoration and dismissal when both rows and count reach zero.

RAvatarGroup and RAvatarGroupPopover accept default-open for initial visibility. To manage visibility in the application, set controlled to true, bind external-open and handle open-change(bool). The callback requests a change. Updating external-open directly does not emit another request. The expanded property reports actual popup visibility. The final column of the avatar provider Gallery uses one shared row index. For controlled popups, bind viewport-width and viewport-height to the host window dimensions. The provider compiler supplies both for instances in Window and Dialog definitions unless explicitly set. Within that viewport, outside presses request dismissal before the popup closes. Rejecting the request preserves scroll position. The popup switches sides when the preferred side has insufficient space and the opposite side has more room. Without viewport dimensions, native outside dismissal occurs first and the component reopens if the application declines.

Run `rustc --edition 2021 verify/avatar-host.rs -o .local/avatar-host.exe` followed by `node reference/avatar-host.cjs` to check both implementations against the pinned React function. Run `python -X utf8 reference/text-live-hints.py` for runtime name changes and visual restoration.

### Colorful avatars

Set `tone: colorful` on RAvatar or RPersona. The default id-for-color follows name. Use a stable ID to keep the same palette when renaming a person. An explicitly empty ID hashes the empty string. The provider compiler resolves literal IDs and names at build time. For dynamic values use the same install_avatar_defaults call as for initials. The color-slot callback returns a one-based index in Fluent's 30-color list. Zero selects neutral when no resolver is installed. Explicit named tones bypass hashing. The resolved-tone output remains stable across theme changes while the theme supplies the actual fill, text and ring colors.

Run `node reference/avatar-colorful.cjs` to compare 35 identities against React computed styles across seven themes and a reset. Run `python -X utf8 reference/text-live-hints.py` for name and ID changes with the Rust callback.

### Active appearance

RAvatar and RPersona accept reduced-motion. The global Tokens.reduced-motion and Tokens.motion-enabled switches also apply. Moving between active and inactive animates avatar opacity over durationFaster, decoration opacity over durationSlower, and scale and ring expansion over durationUltraSlow. Activation uses curveEasyEaseMax and deactivation uses curveDecelerateMin. The ring and shadow stay mounted until their opacity reaches zero.

Run `python -X utf8 reference/avatar-transition.py` on Windows. The test compares four values at 747 sample points against the locked React implementation for ring, shadow and ring-shadow at 32, 56 and 96 logical pixels. Native snapshots check start, intermediate and final frames and compare reduced-motion frames with normal endpoints. Another 936 samples cover unset, first activation, reset, and changes between ring, shadow and ring-shadow. A newly created layer starts at its target geometry and opacity. An existing shadow changes its extent independently when the ring appears or disappears. Native snapshots check immediate activation and removal of both decorations. Rapid reversals after 40, 20, 200, 180 and 120 ms check continuity against Chromium. Each new transition uses the remaining distance for its own property. Separate processes then alternate the 96 px ring-shadow avatar six times at 700 ms intervals with motion enabled and reduced. The probe counts Winit redraw requests and reports intervals within each toggle, excluding the gap between toggles. These timings do not measure display presentation.

RPersona forwards avatar-active (unset, active, inactive) and avatar-active-appearance (ring, shadow, ring-shadow) to its built-in RAvatar. Custom media and presence-only mode render their own content. The combined shadow follows the outer ring. Set surface to the surrounding background for the gap around the avatar. Run `python -X utf8 reference/persona-active.py` to check six sizes with and without a presence badge against Fluent React v9.

## Distribution boundaries

The Cargo library exposes avatar functions and constants through `rufluent::avatar`. It has no Slint dependency. The Slint sources are distributed separately. Importing a component into an application can compile its implementation and resources into generated code. Review the contents of the shipped artifact, including embedded assets, even when no source files accompany it.

The Slint components expose Slint types, properties and callbacks to their consumers. A framework that exposes Slint APIs to its users requires separate licensing review. The [Slint royalty-free license 2.0](https://slint.dev/legal/royalty-free/) restricts distributing applications that expose those APIs. Check the terms applicable to the actual compiler, runtime and target. Keep the verification backends, patched dependencies and React reference tools out of application packages unless their independent distribution terms have been reviewed.

Keep the [published alpha notice](licenses/rufluent-0.1.0-alpha.1.txt) and the [earlier source notice](licenses/rufluent-mit.txt) with the corresponding MIT material. Preserve [Fluent UI notices](licenses/), [icon terms](icons/LICENSE.txt) and any individual source notices for the third-party material you distribute.
