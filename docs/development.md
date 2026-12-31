# Development

## Ruvis acceptance baseline

`[workspace.metadata.rufluent]` in `Cargo.toml` records both local main revisions and the SHA-256 of the Ruvis inventory. The workspace and generated hosts use `../Ruvue/vendor/ruvis`. Build the CLI from that sibling checkout. Generated hosts use the source path embedded when compiling the CLI. Capture tools keep `git` as the default renderer argument and clear `RUVIS_PATH`. The only supported explicit path is `../Ruvue/vendor/ruvis/crates/ruvis`.

Run `python -B tools/ruvis_pin.py --upstream ../Ruvis` to check the locked Cargo graph, inventory and source files against Git objects from both repositories. Add `--host <app.exe>` to check a generated host's own graph and lockfile. On Windows keep `icudtl.dat` beside the executable. Dependency resolution alone cannot establish the provenance of an older binary.

For a local debug host, add `--links` to that command. Keep the original `hosts/<id>/app.exe` and `ruvis/cargo/debug` tree together. The check matches the executable to its Cargo output, follows the recorded dependency fingerprints to the selected libraries, and checks their source paths against the executable's dependency file. It reports the artifact hashes and fails if the evidence has been pruned or is ambiguous. The check does not rebuild any example.

At handoff, check both local `main` branches and multiple host executables together using the existing builds and locked dependency graphs.

```sh
python -B tools/ruvis_pin.py --upstream ../Ruvis --local-main --links --host <official-app.exe> --host <consumer-app.exe>
```

A Rust preview host can export the `ruvue` API from its own `ruvue_api.rs`. That target inherits the host package version `0.0.0` and can report `matchesCli=false`. Check the `generatedApi` source digest and the linked `ruvue-runtime`, `ruvue-view`, `ruvue-web` and `ruvis` libraries.

Rufluent owns component styling, layout and calls to the runtime. Implement and verify compiler and host fixes on Ruvue main and native layout and paint fixes on Ruvis main. Preserve concurrent changes. Record the trigger, baseline, minimal example, observed differences and original thresholds. Include the fix revision and affected issues, or the evidence, rationale and scope for retaining each difference. Update dependencies in order from Ruvis through Ruvue to Rufluent. Check the manifests, lockfiles, transitive packages and generated hosts against the same revision.

A dependency update alone requires provenance checks. After a confirmed fix, group affected scenarios by entry point and send the results back under the original thresholds. For direction layouts, use `python -B tools/visual_recheck.py --manifest <file> --sha256 <digest>` to rescore matching captures together. Use `git` for the default `renderer`. Reuse focused example hosts during styling and reserve the full regression run for completion of all three projects.

Start a fresh host cache for this revision. Use focused examples for style work. Prepare all consumers together before integration. The visual and menu matrix tools namespace caches by revision and record the renderer, host, lockfile and trace digests. Rescoring requires matching provenance. Other capture tools need equivalent evidence before their results count. Retain historical, mixed and unidentified runs only as archives.

Use sibling checkouts named Rufluent, Ruvue and Ruvis. Build the Ruvue CLI from its local main. Prepare the library before the consumers after checkout and whenever scripts, contracts or templates change. Update the bundled renderer in Ruvue before updating the Rufluent revision records and `Cargo.lock`. The Windows example below requires Python 3.11+ and Rust 2024. On other systems omit the executable suffix.

When distributing binaries that include the Chromium broken-image indicators, reproduce the complete copyright, conditions and disclaimer from the generated `target/ruvue/LICENSE-Chromium.txt` in your distribution materials. Keep the notice with any source copies. Rufluent retains its MITNC-1.0 license.

```sh
python tools/design_audit.py
python tools/text_presets.py --check
python tools/prepare.py ../Ruvue/target/debug/ruvue.exe
cargo run --locked -p rufluent-gallery
cargo run --locked -p rufluent-lists
cargo run --locked -p rufluent-listboxes
cargo run --locked -p rufluent-dropdowns
cargo run --locked -p rufluent-comboboxes
cargo run --locked -p rufluent-swatches
cargo run --locked -p rufluent-events
cargo run --locked -p rufluent-pilot
cargo run --locked -p rufluent-typography
cargo run --locked -p rufluent-buttons
cargo run --locked -p rufluent-badges
cargo run --locked -p rufluent-dividers
cargo run --locked -p rufluent-progress
cargo run --locked -p rufluent-images
cargo run --locked -p rufluent-avatars
cargo run --locked -p rufluent-personas
cargo run --locked -p rufluent-fields
cargo run --locked -p rufluent-checkboxes
cargo run --locked -p rufluent-radios
cargo run --locked -p rufluent-switches
cargo run --locked -p rufluent-drawers
cargo run --locked -p rufluent-messages
cargo run --locked -p rufluent-themes
cargo run --locked -p rufluent-tables
cargo run --locked -p rufluent-toolbars
cargo run --locked -p rufluent-tags
cargo run --locked -p rufluent-search
cargo run --locked -p rufluent-selects
cargo run --locked -p rufluent-spins
cargo run --locked -p rufluent-toggles
cargo run --locked -p rufluent-inputs
cargo run --locked -p rufluent-textareas
cargo run --locked -p rufluent-labels
cargo test --workspace --locked
cargo clippy --workspace --all-targets --locked -- -D warnings
```

After a full preparation, if only library `.rv` or `.css` files changed, append `--affected crates/rufluent/src/RTagPicker.rv crates/rufluent/src/RTagPickerControl.rv` to the prepare command, listing every changed file. The tool prepares the library first, follows template references to direct and indirect consumers, repairs missing entries and obsolete factory references, then checks generated references across all consumers. This check only verifies generated references. Run the full command without this option for consumer, dependency, compiler, renderer or dynamic reference changes, or if the scope is uncertain.

## Ownership and grouped checks

Rufluent compares styles, layout and visual states with React and checks when each control calls a standard API, which arguments it passes and how it handles the result. Ruvue owns shared event dispatch, cancellation, binding and IME integration. Ruvis owns native painting, input and accessibility mapping. Send reproducible lower-level failures to the owning project with versions, expected behavior and observations. Keep them open until a corrected build is available and the affected controls and their neighbors pass a grouped integration check.

Dialogs and popovers capture all themes and scales in one matrix per Rust entry. Keep the variant flags and pass `--recheck <run>` to rescore a matrix from this revision.

```sh
python -B tools/dialogs.py <cli> git <dialogs-web>
python -B tools/dialogs.py <cli> git <dialogs-web> --recheck <dialogs-run>
python -B tools/popovers.py <cli> git <popovers-web> --recheck <pinned-popovers-run>
```

## Review saved results in batches

Use the same saved frames for all affected controls. The first command below compares Gallery controls, sidebars and gaps from one native capture and four browser recordings. Append `--verify-only <batch-folder>` to check the input and report hashes without measuring pixels. Use `gallery_pixels.py --pairs` with multiple pair lists for independent examples. Put every region for a frame in one pair.

```sh
python -B tools/gallery_batch.py <native> <controls> <groups> <panels> <rail>
python -B tools/parity_batch.py <manifest.json>
python -B tools/combobox_batch.py <cli> <ruvis> --interleave <general> <composition> --ime <keys> <detail> <replace> <replace-detail>
```

The parity manifest identifies `cli` by SHA-256, `revision` by renderer commit, and `groups` by suite name. Use `main`, `spin`, `ime`, `events`, `motion` and `tags`. Each group stores the relative paths `index` and `report`, plus `sha256` of the report. The tag index is `records.json`. Use `--only motion tags` to review a subset. Read the path counts separately from the assertion counts. Invalid groups appear under `invalid` and are excluded from `validTotals`.

### Replay archived example matrices together

Use a manifest to check multiple saved native example matrices without running their CLIs. Each group names one original directory. Record the SHA-256 of each file when the run is archived. Each path is absolute or relative to the manifest. Replace the example hash placeholders with the actual values.

```json
{
  "groups": {
    "inputs/light-and-dark": {
      "folder": "inputs-run",
      "capture": "<SHA-256 of capture.json>",
      "report": "<SHA-256 of report.json>",
      "pairs": "<SHA-256 of pairs.json>"
    }
  }
}
```

```sh
python -B tools/visual_archive.py <manifest.json>
python -B tools/visual_archive.py <manifest.json> --pixels
```

The first command verifies the original reports, host identity fields, actions, traces, screenshots and five matching browser samples per image. A group without screenshots still needs an empty pairs array. The second command also measures every verified pair and its named regions. The pixel tool checks each reference before sharing a difference map across byte-identical browser and native pairs. Scales, probes, thresholds and failures stay separate.

Read the new report under `target/rust/archive-*`. Invalid evidence takes precedence and returns 2. Valid groups with recorded differences or flagged pixels return 1. A clean batch returns 0. Archived paths and hashes describe their original runs. Compare the current build separately.

### Rescore multiple suites with their original checks

Group captures that use the same CLI and renderer path. Supply the original browser reference and native directory for each suite. The native directory's `pairs.json` records the original browser image paths.

```sh
python -B tools/visual_recheck.py <CLI> <Ruvis> --jobs 2 --recheck images <images-web> <images-native> --recheck sliders <sliders-web> <sliders-native>
python -B tools/visual_recheck.py --help
```

For different CLI builds or workspaces, combine saved plans in a single offline run. Each review with valid evidence writes a reusable `replay.json` beside `groups.json`, including reviews with recorded differences.

```sh
python -I -B tools/visual_recheck.py --manifest <first>/replay.json --manifest <second>/replay.json --jobs 2
```

Paths in a plan are relative to that file unless absolute. The top-level `groups` object maps each label to `suite`, `cli`, `renderer`, `cwd` (the original workspace root), `reference` and `native`, plus the SHA-256 digests `capture`, `report` and `pairs` of the original JSON files. To verify the plans themselves, give one `--sha256` per plan in the same order. Only the current tool directory supplies scorer code. The earlier workspace supplies any required example or test inputs. Identical entries in the same base directory share one result. Aliases keep their labels and identify the original with `reusedFrom`. Use the merged `replay.json` to repeat the checks and `archive.json` for the common pixel viewer.

Use `listboxes` and `listboxes_controlled` in the batch above for new Listbox runs. For older captures without `capture.json`, supply both variants to the offline command together.

```sh
python -B tools/listbox_batch.py --recheck default <web> <native> --recheck controlled <controlled-web> <controlled-native>
```

This command replays the original Listbox scoring rules against saved steps, measurements and images. The output under `target/rust/listbox-review-*` identifies runs without capture-time receipts. Supply `--pins <index> <sha256>` to verify files covered by an independent index with `root` and `sha256` entries. A matching old report only confirms reproducibility on the available files. A valid batch also writes `pairs.json` for the pixel viewer.

Reuse a previously checked batch with one command. Use the path and SHA-256 printed together at the end of the first run. The manifest pins the files at review time. The tool checks every step and region again and computes pixel differences once per distinct pair of image hashes, scale and crop coordinates.

```sh
python -B tools/listbox_batch.py --replay <replay.json> <sha256>
```

For a TagPicker batch use `tag_picker` and the first browser reference. The tool reads the original scenario order and the other reference directories from `report.json` and `pairs.json`. This works for both single-scenario recordings and groups captured with `--include`.

Each `--recheck` takes a suite name and two directories. Duplicate entries run once. Use `--jobs` to run one to four suites at a time. The default is two. The tool reads the CLI for its digest and runs only Python scorers. Each scorer checks its original inputs, including any required sources or action files. The batch compares rescored reports and regions against the originals. It writes a new `target/rust/visual-review-*/groups.json`. Exit code 0 means every check passed. Code 1 preserves observed differences. Missing evidence or a changed result takes precedence with code 2. Other groups still run. An archived renderer path cannot identify the renderer revision now in use.

If every input can be verified, the output directory also contains `archive.json` with the current hashes of the original reports, capture records and image pair files. Use it to build one pixel review page even when known differences remain. Invalid evidence prevents manifest generation.

```sh
python -B tools/visual_archive.py <review-directory>/archive.json --pixels
```

### Avatar, Persona and Spinner

Each command submits the light and dark themes at 1× and 2× together for one example entry. Match the Persona reference to its entry variant. For Spinner, submit all 16 standard and intermediate scenarios together. Each scenario starts with a fresh clock. The separate delay entry runs once.

~~~sh
python -B tools/avatars.py <cli> <ruvis> <avatar-reference>
python -B tools/personas.py <cli> <ruvis> <persona-reference> [--badges | --rtl | --photos]
python -B tools/spinners.py <cli> <ruvis> <standard-reference> --with-intermediate <intermediate-reference>
~~~

Append `--recheck <capture>` to check the scenarios, image hashes, trace and original score offline. Reports and difference images go to a fresh directory under `target/rust`. Exit codes are 0 for a pass, 1 for retained findings and 2 for validation or execution errors.

### ComboBox and SpinButton checks

The ComboBox batch accepts either or both suites. It uses one native matrix per template and retains a separate report per scenario group. To replay the entire capture offline, repeat the command with `--recheck <batch-folder>`. A replay checks the saved host counts, group summaries and complete reports against the recomputed results. Missing or inconsistent evidence produces exit code 2 and an entry in `incomplete`. Independent groups still run. The two key-edge diagnostics bypass platform default actions. They stay separate from the full-key comparisons. A saved result describes the recorded build only. Capture changed inputs again and keep the previous output for comparison.

Review all three detailed composition traces from a saved ComboBox batch with one command. Supply the two existing event reference directories. This audit checks the native contract and lists Chrome mismatches separately. Exit 0 means the native contract passed, 1 indicates a native violation, and 2 indicates invalid evidence.

```sh
python -B tools/composition_audit.py --batch <combo-batch> <detail> <replace-detail>
```

To exercise listener cancellation, run `node tools/reference/composition_prevent.cjs` from the workspace root. Pass the printed reference directory to the next command. It tests the ComboBox at four profiles, plus Input and Textarea at light 1×, in one native matrix. Append `--recheck <capture>` to replay all 144 paths from the original run. It returns 1 for any browser or native difference, 2 for invalid evidence, and 0 only when both checks pass.

```sh
python -B tools/composition_prevent.py <cli> <ruvis> <reference>
```

Run all SpinButton checks below with up to four native hosts. The two limit directories serve different purposes. The first contains the two release times. The second covers both bounds, both hit targets, release and leave. Include any combination of the four option groups. The output directory appears on the first line.

```sh
python -B tools/spin_batch.py <cli> <ruvis> --edit <plain> <formatted> <decimals> --empty <keys> <editing> <pointer> --hold <timers> <pointer-clock> <limit> --safety <limits>
```

Repeat the same command with `--recheck <batch-folder>` to verify inputs and rescore the recorded traces without a new build. The batch keeps the strict findings in separate group reports. `--spin-ax <adapter>` additionally runs the Rust example once for all numeric snapshots. The optional projections leave those strict findings unchanged. Exit codes are 0 for a strict pass, 1 for differences and 2 for invalid evidence.

SpinButton holds share one host across both themes and scales. Supply `--with-limit` to run the two release times in the same matrix. The command writes the hold results to `report.json` and the optional limit results to `spin_limit.json`. Append `--recheck <batch-folder>` to rescore all saved scenarios.

To locate a callback mismatch, run four hold profiles, two release-first cases and three leave-first cases together. The command retains the actions and assertions and adds read-only snapshots. Use the zero-based indices in `calls.json` to compare arguments and order for `Limit` and `Rejected`. The boundary cases compare requests before each edge, immediately after it and after waiting. Append `--recheck <batch-folder>` to check all nine cases offline. Exit 1 indicates a difference or continued requests after stopping. Exit 2 indicates invalid inputs or evidence. Save the source revisions at capture time because a host path alone cannot identify a renderer revision.

~~~sh
python -B tools/spin_calls.py <cli> <ruvis> <timers> <pointer> <limit> <leave>
~~~

```sh
python -B tools/spin_hold.py <cli> <ruvis> <timers> <pointer> --with-limit <limit>
python -B tools/spin_hold.py <cli> <ruvis> <timers> <pointer> --nested <spin_nested.cjs output>
python -B tools/partial_raster.py --group <reference> <native> <probe-1> --group <reference> <native> <probe-2>
```

The raster command shares decoding and original region measurements across probes for each reference and native pair. Use additional groups for other pairs. Each numbered file corresponds to one group in command order. The ordinary comparison determines the result, including when the diagnostic passes. Exit 1 indicates ordinary differences. Exit 2 indicates invalid evidence.

Batch replay checks every recorded region. If any frame includes the 4 CSS px margins, all profiles must include them, with budgets based on visible pixels. Each region's `referenceChange` compares the ordinary Chrome image with the diagnostic image. For each ordinary failure, `failedRegionGroups` records the first matching condition in order. The native image fails against both images, the two browser images exceed the limit against each other, or only the ordinary comparison fails. These observations do not establish cause or waive failures.

## Check standalone Rust examples

After preparing the workspace, run the following command from its root with the pinned reference dependencies installed in `tools/reference`.

```sh
python -B tools/example_windows.py ../Ruvue/target/debug/ruvue.exe git
```

The runner reads each example package's entry and scenario from its manifest. For other standalone windows it inspects the element tree twice, 32 ms apart, checking identifiers and geometry. It writes the plan, individual traces, logs, `cases.json` and `coverage.csv` under the printed `target/rust` directory. Template coverage counts direct component references in passing examples. A conditional branch may still be hidden. Use the browser comparisons below to verify interaction and rendering.

Run the additional interaction scripts separately. For each standalone window in `src/Name.rv` other than the main entry, this mode uses the package’s `Name.json` when present. For example, `examples/providers/Form.json` drives `examples/providers/src/Form.rv`. Its report covers only the templates with matching scripts. These windows already count toward the startup sweep.

```sh
python -B tools/example_windows.py ../Ruvue/target/debug/ruvue.exe git --additional-scenarios
```

A window can have several independent scenarios. For `Triggers.rv`, `Triggers.json` checks keyboard and pointer activation. `TriggersDisabled.json` starts from the initial state, clicks five disabled buttons and checks each click location. Register extra scripts in the tool’s `SUPPLEMENTAL` table. Each result in `cases.json` uses the plan’s `caseId`. A window counts once toward template coverage only when all its scenarios pass.

## Components

Use Fluent names with an R prefix. For example, `<RTitle1>Overview</RTitle1>` and `<RBody1>Details</RBody1>` forward content to the same text renderer. Edit the shared [text implementation](../crates/rufluent/src/typography/RText.rv) and [entry generator](../tools/text_presets.py). Run the generator without `--check` after changing its template. Button variants use `appearance`, `size`, `shape` and `disabled` on RButton.

## Browser comparisons

Install dependencies using `npm ci` in tools/reference. Run `node typography.cjs`, `node buttons.cjs` or `node capture.cjs` there with Chrome installed. Each prints its own reference folder. From the workspace root, run the corresponding Python script in tools (typography.py, buttons.py or pilot.py) with the CLI path, ../Ruvue/vendor/ruvis/crates/ruvis and the absolute reference folder as arguments. Use Pillow 12.1 or newer. [Comparison criteria](parity.md) apply independently to each case.

Run `node inputs.cjs` for the input matrix and `python tools/inputs.py` with the same three arguments. The browser records DOM input, React onChange and DOM change separately.

For an independent check of visible event history, run `node inputs.cjs --history` from tools/reference. From the repository root, run `python -B tools/inputs.py <cli> <ruvis> <reference> --history`. Append `--textarea` to both commands for multiline editors. The measured output rectangle is checked whenever present. At most 1% of its pixels may differ by more than 8 in any RGB channel. The empty initial log has no region. Reports include the non-gray pixel counts on both sides. The history flag requires a measured reference. Append `--recheck <original-native-run>` to reuse an existing native capture with matching actions and tool identity. This checks the renderer path, so record its revision separately.

Use `:input-tab-index="order"` on RInput and RSpinButton, or
`:textarea-tab-index="order"` on RTextarea. The inner editor accepts 0 for
normal Tab order and -1 for explicit focus only. Omitting the prop leaves
native navigation unchanged. A disabled editor stays outside Tab order.

Run `node tools/reference/editor_tabs.cjs` and then
`python tools/editor_tabs.py <cli> <renderer> <reference>` from the repository root.
The four variants share a host. Both editor tabs and the input pixel matrix
accept `--recheck <capture>` for offline review. Keep `--textarea` last for multiline inputs.

Run `python tools/catalog.py --check` after installing the reference. [Catalog](catalog.json) maps capitalized exports including providers and utilities, excluding DATA constants. A path indicates a matching public name only. Null means no matching entry point. Run without `--check` to refresh it.

### Look up a Rust component

Look up a public name such as `components.RDropdown` in the [contract index](contracts.json). Each entry lists its `rustImport`, the value type and required flag for each input, slots, models and declared component events. The `arguments` array preserves handler argument order. The optional `eventObjectIndex` is zero-based. For example, `RNavItem.click` passes a live `PointerEvent` as argument zero. `RDropdown.optionSelect` passes a `String` followed by a `Vec<String>`. Ordinary DOM listeners forwarded to the root element do not appear in the declared events list.

The optional `usage` section covers sizing, provider tokens, composition, focus, accessibility and keyboard behavior. Open the repository-relative file at `components.RDropdown.usage.example` to see the dropdown in a consumer. For components without a guide, use the catalog's `templateReferences` to find examples.

Run `python -B tools/component_contracts.py ../Ruvue/target/debug/ruvue.exe --check` to compare the index with the current CLI exports. After changing [usage notes](../tools/component_usage.json) or a public interface, refresh the catalog and run the same command without `--check`. It uses `ruvue exports` and opens no windows.

### RLabel

`node labels.cjs` -> `python tools/typography.py <cli> <ruvis> <reference> --labels`

### Live Rust events

Follow the [component design standard](design.md). In the [event consumer](../examples/events/src/App.rv), both editors pass through `@beforeinput` and `@input` as `InputEvent`, and `@change` as a commit-time `Event`. Read the editor value from `event.target().value`. The wrapper is the current target. Model requests use `@update:modelValue`. The test verifies cancellation, propagation, controlled rejection, disabled clicks and repeat focus without edits.

Run `node events.cjs` from tools/reference, then run the commands below.

```sh
python tools/gallery.py ../Ruvue/target/debug/ruvue.exe git --matrix
python tools/events.py ../Ruvue/target/debug/ruvue.exe ../Ruvue/vendor/ruvis/crates/ruvis
python tools/event_parity.py <events-web-directory> <events-native-directory>
```

### Batch pixel comparison

Run one of these commands from the repository root with Pillow installed. Each run prints a fresh directory under `target/rust`. Open `index.html` to filter by name, inspect the two captures and overlay the changed pixels. Keep the original PNGs in place. The viewer links to them. Use `report.json` or `frames.csv` for automation.

```sh
python -B tools/gallery_pixels.py --desktop <previous-gallery> <current-gallery>
python -B tools/gallery_pixels.py --match <browser-directory> <native-directory>
python -B tools/gallery_pixels.py --pairs <manifest.json>
```

Run `python -B tools/gallery_tiles.py <gallery-pixels-directory> --tile 10` for a browser batch with a common CSS viewport and explicit integer scales. Use aligned scenes. The grid follows screen coordinates, so scrolling can move different controls through one cell. The tool verifies both image hashes and counts physical pixels where any channel differs by more than 8, once per frame. Each cell shows the worst sample at each scale in browser, Rust and amplified difference order. This offline diagnostic leaves all acceptance thresholds unchanged.

Run `python -B tools/gallery_hotspots.py <unpacked-atlas>` to review repeated differences
without rendering again. The tool checks the frame and region tables against `SHA256SUMS`,
verifies selected image hashes and recomputes the RGB scores for those regions.
The review includes all flagged regions and regions where at least 0.5% of pixels
differ by more than 8 in any channel. This filter leaves the 1% failure threshold
unchanged. Identical pairs share a preview only within a group and region name.
Keep the unpacked atlas in place so the generated HTML can link to the original frames.
The review reuses recorded solid-color probe results and does not replace full validation.

For saved browser manifests, derive regions once with
`python -B tools/gallery_regions.py <manifest.json> <new.json>`, then run
`python -B tools/gallery_pixels.py --pairs <new.json>`. Keep the original capture paths.
Each unannotated frame needs a `state` pointer to the five matching screenshot hashes,
a light/dark profile prefix such as `dark-2-`, and its matching 1× or 2× counterpart.
The tool reads CSS rectangles on the object containing the hashes, including nested
`x, y, width, height` fields and four-number `bounds` arrays in that order.
Only use recorders with those units. Empty and offscreen rectangles are counted
separately. Existing regions and flat-color probes are preserved. In the viewer,
choose a region to step between frames that contain the same name. Numbered paths
refer to recording positions, so check the label if the list changes order.

- `--desktop` reads both inventories from `gallery.py --matrix`, verifies the PNG hashes and flags any RGB difference.
- `--match` pairs top-level PNGs by name, ignoring `*.diff.png`. Each browser PNG must match five consecutive captures recorded in `frames/attempts.jsonl` under the browser directory.
- `--pairs` accepts a JSON array such as `[{"id":"light-1/open","web":"target/rust/web/open.png","native":"target/rust/native/open.png"}]`. Paths are relative to the working directory. Set `attempts` to point to a different capture log or supply `state` such as `"target/rust/web/light-1.json#/states/0/hashes"` for an array of five hashes.

Browser comparisons flag frames where over 1% of pixels differ by more than 8 in any RGB channel. Use this ranking alongside the [component checks](parity.md) for geometry, local regions, flat colors and interactions. A small control can fail its own checks even when the entire frame passes. Exit codes are 0 for no flags, 1 for flagged frames and 2 for invalid inputs, including missing partners, size mismatches or unstable samples.

Group related controls in one view. Batch the theme, scale and motion variants and capture one native PNG with its node data per sampled state. To review multiple areas, add `regions` to the same pair and rerun `--pairs` on the saved files. Provide a unique name and a browser-measured `[x, y, width, height]` in CSS pixels for each area. Set `scale` to the capture scale (default 1). The tool computes a single difference map, expands each area by 4 CSS pixels per side and clips to the viewport. Optional `probes` are flat-color sample points in viewport CSS coordinates.

```json
[{
  "id": "light-2/toolbar",
  "web": "target/rust/web/toolbar.png",
  "native": "target/rust/native/toolbar.png",
  "scale": 2,
  "regions": [
    {"name": "Save", "box": [16, 12, 80, 32], "probes": [[24, 20]]},
    {"name": "Cancel", "box": [104, 12, 80, 32]}
  ]
}]
```

Select an area in the viewer to zoom both images together. See `regions.csv` for the individual results. A failing frame, a failing region or a flat-color channel difference above 1 returns 1. Overlapping areas are judged individually and count only once in the full-frame statistics. Run `python -B tools/gallery_pixels_test.py` to exercise these rules without building Rust.

For each button example, run its Chrome command from `tools/reference`, then run the matching native command from the repository root. The optional `--status` records the visible activation history inside FluentProvider. Without it the original button-only reference remains available. Each example batches the four theme and scale combinations into one screenshot matrix. Split button names and fallback labels use separate semantic checks. Append `--recheck <run-directory>` to reuse the sealed matrix, trees and semantic traces. Combine the four `pairs.json` files with `python -B tools/gallery_pixels.py --pairs <file> ...` to compare the frames, event text and individual controls. The frame and history checks with `--status` each allow at most 1% of pixels above an 8-level RGB channel difference. Control flat samples retain the one-level limit.

```text
node split_buttons.cjs --status
python -B tools/compound.py <cli> <ruvis> <split_buttons-web> --split
node button_icons.cjs --status
python -B tools/compound.py <cli> <ruvis> <button_icons-web> --icons
node compound.cjs --status
python -B tools/compound.py <cli> <ruvis> <compound-web>
node menu_buttons.cjs --status
python -B tools/compound.py <cli> <ruvis> <menu_buttons-web> --menu
```

In `tools/reference`, run `node spins.cjs --status`, `node spins.cjs --status --ax`, `node selects.cjs --status` and `node links.cjs --status`. Use the same mode for both SpinButton references. Each example runs both themes and scales in one host invocation. The controls, visible logs and whole frame share one screenshot per state. Each area fails if more than 1% of its pixels differ by over 8 in any RGB channel.

Append `--recheck <native-run-directory>` to reuse saved actions, traces and images. Pass all three `pairs.json` files to `python -B tools/gallery_pixels.py --pairs` to review individual regions together. The edit and empty-value checks in `spin_edit.py` and `spin_empty.py` also support offline rechecking. The latter checks the source hash of `Empty.rv` as well.

```text
python -B tools/spins.py <cli> <ruvis> <spins-web> <spins-ax>
python -B tools/selects.py <cli> <ruvis> <selects-web>
python -B tools/links.py <cli> <ruvis> <links-web>
```

Run the five release and leave scenarios together in one host with the command below. Append `--recheck <native-run-directory>` to verify saved actions and traces. To run a single group, omit `--with-leave` and its path, or supply the leave reference with `--leave-first`. Combined runs prefix the leave cases with `leave-`.

After a 600 ms hold and release in place, React 9.75.0 requested the maximum six more times before the pointer left. Rufluent stopped the timer on the matching pointer release. Both subsequent history snapshots differ, so the strict command exits with 1. Numeric projections do not affect request counts.

```text
python -B tools/spin_limit.py <cli> <ruvis> <spin-limit-web> --with-leave <spin-leave-web>
```

Run `node checkboxes.cjs --status` and `node radios.cjs --status` in `tools/reference`. Each native example runs one matrix across both themes and both scales. Each frame supplies the controls, border samples and visible event history. The history must match the recorded text. At most 1% of pixels in the history or frame may differ by more than 8 in any RGB channel. Omit `--status` to reproduce the controls-only reference. Append `--recheck <run-directory>` to either command to reuse its trace and PNGs without compiling. Feed the resulting `pairs.json` to `tools/gallery_pixels.py --pairs` for local comparisons.

```text
python -B tools/checkboxes.py <cli> <ruvis> <checkboxes-web>
python -B tools/checkboxes.py <cli> <ruvis> <radios-web> --radio
```

Run `node switches.cjs --fluent` in `tools/reference` and pass its output directory to `tools/switches.py` below. Both paths press and release the center of Reverse and then move to the page edge. Chrome pauses the switch transitions during click propagation so the samples at 0, 50, 100, 150 and 200 ms include the start of reduced motion. One native matrix covers eight profiles. Each of 120 screenshots supplies the full frame, nine switch regions and two helper regions for the button and event text. Regions include a 4 CSS pixel margin. Edge errors may reach 1 CSS pixel and flat samples may differ by one channel level. At most 1% of each region and frame may differ by more than 8 in any RGB channel. The browser script without the flag preserves the original switch-only reference and skips the helper regions.

For the Image and Slider scenes, run `node images.cjs --fluent` and `node sliders.cjs --fluent` in `tools/reference`. Pass each capture directory to the corresponding Python command below. See [helper button checks](helper-buttons.md) for keyboard, pointer and log coverage.

Each of `tools/switches.py`, `tools/sliders.py` and `tools/images.py` runs one `--matrix` for all applicable themes, scales and motion settings. Each capture includes a tree observation immediately before the screenshot. Replace each `<…-run>` below with the directory printed by the corresponding initial run. Combine the resulting `pairs.json` files to inspect several groups together.

```sh
python -B tools/switches.py <cli> <ruvis> <switches-web>
python -B tools/switches.py <cli> <ruvis> <switches-web> --recheck <switches-run>
python -B tools/menus.py <cli> <ruvis> <nested-menus-web> --nested
python -B tools/menus.py <cli> <ruvis> <nested-menus-web> --nested --recheck <nested-run>
python -B tools/menu_matrix_test.py
python -B tools/gallery_pixels.py --pairs <switches-run>/pairs.json <sliders-run>/pairs.json <images-run>/pairs.json
```

The menu, menu motion and keyboard search runners use one matrix per Rust entry. The nested test runs a separate host for the standalone trigger. Keep each run directory in place. Repeat its variant flag and supply the printed run path to recheck the same images, input scripts and event traces. Browser region labels remain stable even when the accessibility tree names a menu after its trigger.

Menu runs save one byte-for-byte copy of each shared auxiliary script. You can recheck from a different checkout if the script contents match. For older runs, the original script must still be available at the recorded path.

`--recheck` validates actions, CLI hash, renderer path, matrix trace and PNG hashes. It reads the original evidence and writes a new report without starting the CLI. This verifies the saved run. After changing a component, host or renderer, recapture the affected groups first.

### Gallery contexts

Run `node context-providers.cjs` in `tools/reference` and pass its output directory to the checker. From the repository root, after preparing the library and Gallery, run

```sh
python -B tools/gallery_contexts.py ../Ruvue/target/debug/ruvue.exe ../Ruvue/vendor/ruvis/crates/ruvis <context-providers-web-directory>
```

The checker runs light and dark themes at 1× and 2×. It checks the current breadcrumb and compares avatar, skeleton and breadcrumb dimensions with React. It verifies file rows, actions and sort direction before and after reversing the order, then checks keyboard changes to the contact requirement, error descriptions, clearing and reopening the page. Screenshots are retained for review. The script does not score full-page pixel parity.

In the Gallery, open **Buttons**, expand **More actions**, then choose
**Place a report shortcut**. The **Open report** button starts beside
**Summary** in the outlet provided by `RPortalMountNodeProvider`. Choose
**Move to activity** to set an explicit destination on `RPortal`.
Tab and Shift+Tab follow the displayed button. Hide and show it, then
choose **Activity** to check the number of opens and the last location.

Run the [shortcut matrix](../apps/gallery/shortcuts-matrix.json) from
the workspace root. The checker uses both themes and both pixel ratios.
It verifies placement, keyboard order, activation counts and removal.

```sh
python -B tools/gallery_shortcuts.py ../Ruvue/target/debug/ruvue.exe ../Ruvue/vendor/ruvis/crates/ruvis
```

In the Gallery, choose **Cards**, open **Report details**, and dismiss
the inline drawer. Use **Edit feedback** to edit a reviewer note. Escape,
the backdrop, and **Close editor** leave an unsaved draft open. Save the note
to keep it for this session, or discard the draft to restore the saved value.

Choose **View notifications** on the same page to resize the Owner column.
Press Left or Right for 20-pixel steps, or hold Shift for 5-pixel steps. The
allowed width is 100 to 240 pixels. Enter, Space, and Escape leave resize mode
and return focus to the resize button. The last width stays in effect.

Run the [report matrix](../apps/gallery/report-matrix.json) in both themes
at 1x and 2x. The checker also verifies warning descriptions, focus and
the column header's accessible name at each width.

```sh
python -B tools/gallery_reports.py ../Ruvue/target/debug/ruvue.exe ../Ruvue/vendor/ruvis/crates/ruvis
```

For a separate visual check of the contact card, run `node gallery-contact.cjs` in `tools/reference`. Compare the output of `gallery_contexts.py` with this new reference. The check uses the card origin in each window, compares the seven boxes and their four-pixel margins without scaling, and checks the card border and fill. The report preserves the differences for every state.

```sh
python -B tools/gallery_contact.py <gallery-contexts-directory> <gallery-contact-web-directory>
```

### Review guide keyboard navigation

Run `node gallery-guide.cjs` in `tools/reference`. From the workspace root, use its printed reference directory and a fresh output directory under `target/rust`. Prepare the component library and Gallery before running the native matrix.

```sh
python -B tools/gallery_guide.py prepare target/rust/guide <gallery-guide-web-directory>
ruvue test -p rufluent-gallery --matrix target/rust/guide/matrix.json --engine native --ruvis-path ../Ruvue/vendor/ruvis/crates/ruvis --json > target/rust/guide/trace.json
python -B tools/gallery_guide.py check target/rust/guide <gallery-guide-web-directory>
```

The Gallery reaches the same trigger by explicit focus that React reaches with Tab. The next 15 keyboard actions test selection, focus, close and reopen. The comparison aligns the two popover origins and checks the relative geometry and pixels of the header, its icon, the dismiss button and seven footer regions with a 4 CSS pixel margin. The check includes both button fills, page text and per-region exact pixel counts. Each open state produces a footer difference image under `diff/`. It does not assess the absolute trigger position or the entire Gallery page.

Recheck stored actions, trees and screenshots without starting a browser or a native executable. Each command writes to a new directory under `target/rust`. The first checks both themes at 1× and 2×. In the second, repeat `--recheck EXAMPLE WEB NATIVE` to group independent examples. Use `default`, `brand`, `navigation`, `count` or `guide`. Duplicate groups run once. An invalid group is recorded in `groups.json` and the remaining groups still run. Exit code 2 indicates invalid evidence, 1 indicates differences, and 0 indicates a pass.

```sh
python -B tools/gallery_guide.py recheck target/rust/guide <gallery-guide-web-directory>
python -B tools/teaching.py --recheck default <default-web> <default-native> --recheck brand <brand-web> <brand-native> --recheck guide <gallery-guide-web-directory> target/rust/guide
```

The independent examples compare the new measurements with the original report. New captures include a `capture.json` file with hashes. Older captures without that file have `pinned` set to `false` in `groups.json`. Their results can be reproduced, but the review cannot confirm the original binary or the identity of every input.

### Field labels and editor context

Run `node fields.cjs` in `tools/reference`, then `python -B tools/fields.py <cli> <ruvis> <reference>` from the repository root. A single native matrix runs both label orientations at each theme and scale. The initial screenshot of each layout supplies regions for fields, labels, editor frames, text, validation messages and hints. The remaining steps check focus, accessible names and descriptions, values and alerts. Both examples use a Rotate button to switch to horizontal layout. Its bounds are checked as a separate region in the pixel report.

Append `--recheck <native-directory>` to reuse the saved matrix. Run `python -B tools/gallery_pixels.py --pairs <native-directory>/pairs.json` for the regional report.

### Caret and positioned text

Run `node caret_order.cjs` from `tools/reference`. Use its output directory as the reference for both commands from the repository root.

```sh
python -B tools/caret_order.py inputs <cli> <ruvis> <reference>
python -B tools/caret_order.py textareas <cli> <ruvis> <reference>
```

Each command generates a fixture from its example in the package’s ignored target directory. One host covers four variants. A focused editor with a collapsed selection precedes two positioned copies of the same input log. The fixture changes their order and distance without moving focus. Each of eight states per variant uses one image and two measured text rectangles. Both sides must agree on the presence of non-gray pixels. Within each rectangle at most 1% of pixels may exceed an RGB channel difference of 8. Counts of non-gray pixels are reported separately.

Chrome checks the bounds and corner radius of the first 12 outlined controls against `tools/reference/caret_outline.json` in every frame. The same image supplies 48 additional 4 × 4 CSS pixel crops in `pairs.json`. The region names include the control and corner (TL, TR, BL or BR). Use the gallery pixel report for these diagnostics. The 1% text rule applies only to the two log labels.

Keep the generated fixture, capture directory and reference. Append `--recheck <capture-directory>` to verify the saved actions, traces, hashes and crops without rebuilding. Pass both `pairs.json` files to `tools/gallery_pixels.py --pairs` to inspect the images.

### Textarea

[RTextarea](../crates/rufluent/src/RTextarea.rv) uses the native textarea and shares [editor CSS](../crates/rufluent/src/editor.css) with RInput. Use `textarea-id` for association with RLabel. The standalone matrix covers three sizes, outline and two filled appearances, editable, disabled, read-only and invalid states. The default editor uses `resize: none`. Dragging the lower-right corner leaves its dimensions unchanged. Explicit resize modes and deprecated shadow variants remain unverified.

Run `node textarea_drag.cjs` from tools/reference, then `python -B tools/textarea_drag.py <cli> <ruvis> <reference>` from the repository root with the printed reference directory. The four profiles check 36 controls each without additional screenshots. The visual matrix also checks an 8×8 CSS pixel area inside the lower-right corner of every editor. The maximum channel difference there must not exceed 8.

The `resize` prop on `RTextarea` accepts `none` (default), `horizontal`, `vertical` and `both`. The inner textarea resizes within the flex constraints of its wrapper. Run `node textarea_resize.cjs` in tools/reference, then `python -B tools/textarea_resize.py <cli> <ruvis> <reference>` at the repository root. The example drags 20px right and 16px down inside 160px wrappers. All four modes share one screenshot before and one after dragging. Geometry may differ by up to 1px. In each field expanded by 4px and each bottom-right 12×12px corner, at most 1% of pixels may differ by more than 8 in any RGB channel. Append `--recheck <native-directory>` for offline verification.

Run `node textarea_resize.cjs --flex` in tools/reference and pass its output directory to the same Python command to test flexible wrappers with a 200px minimum width. Drags proceed from right to left to check horizontal growth and sibling displacement. Combine the regions with `python -B tools/gallery_pixels.py --pairs <fixed-result>/pairs.json <flex-result>/pairs.json`.

Run `node textarea_resize.cjs --limits` for a single page with three sizes and all four resize modes. Pass its output directory to the same Python command. Each theme and scale records six states, including a drag past the maximum, a 16px reverse drag and a return to minimum size. Small, medium and large heights range from 40 to 200px, 52 to 260px and 64 to 320px respectively. All 12 editors share one image per state.

Run `node inputs.cjs --textarea` from tools/reference. From the repository root, run

```sh
python tools/inputs.py ../Ruvue/target/debug/ruvue.exe git <reference> --textarea
../Ruvue/target/debug/ruvue.exe test -p rufluent-events --engine native --ruvis-path ../Ruvue/vendor/ruvis/crates/ruvis --scenario examples/events/multiline.json
```

## Toggle buttons

`RToggleButton` uses the same `RButton` template and CSS. Use `<RToggleButton :default-checked="true">Follow</RToggleButton>` for an initial selection. A click listener receives a live `PointerEvent` before the selection request. Calling `event.prevent_default()` cancels that request. A supplied `:checked` remains authoritative even without a listener. Use `@update:checked` to accept or reject a proposed value, or `v-model:checked` for two-way binding. The persistent state is exposed through `aria-pressed`.

From `tools/reference`, run `node buttons.cjs --toggle`. From the workspace root, run `python -B tools/buttons.py <cli> git <reference-directory> --toggle`. Each of the 15 frames checks 60 logical boxes and selection states, including the layout changes caused by the thicker selected outline.

For custom state colors, run `node button_themes.cjs` in `tools/reference` and `python -B tools/button_themes.py <cli> git <reference-directory>` at the root. The [example](../examples/themes/src/Buttons.rv) sets distinct colors for selected, hovered and pressed controls. The text and number remain separate children on both sides to preserve inline measurements.

Run `node field_themes.cjs` in `tools/reference`, then `python -B tools/field_themes.py <cli> git <reference-directory>` at the root. The [form example](../examples/themes/src/Fields.rv) changes 16 tokens, hovers over eight fields and switches back to the default palette before restoring the overrides.

For menu labels, icons, dividers and switch indicators, run `node menu_themes.cjs` in `tools/reference`, then `python -B tools/menu_themes.py <cli> git <reference-directory>` at the root. The [menu example](../examples/themes/src/Menus.rv) uses distinct resting, hovered, pressed and disabled colors. Release the pointer outside the command to keep the same selection.

For links, compound buttons and breadcrumbs, run `node command_themes.cjs` in `tools/reference`, then `python -B tools/command_themes.py <cli> git <reference-directory>` at the repository root. The [command example](../examples/themes/src/Commands.rv) exercises keyboard focus, hover, press and theme restoration. Release on the target before moving away so the browser does not drag-select text.

For surface shadows and keyboard focus, run `node elevation.cjs` in `tools/reference`, then `python -B tools/elevation.py <cli> git <reference-directory>` at the root. The [elevation example](../examples/themes/src/Elevation.rv) uses four distinct shadow tokens and toggles back to the standard theme. Keep `tools/cards.py --choice` as the original timed input. To compare independent Playwright clicks, also run `python -B tools/cards.py --choice --separate-clicks <cli> git <card-choice-reference>`. This second run advances the simulated clock between consecutive clicks and writes a separate report.

In `tools/reference`, run `node status_themes.cjs` and keep the printed reference directory. From the root run `python -B tools/status_themes.py <cli> git <reference-directory>`. The [status example](../examples/themes/src/Status.rv) checks presence, persona, ratings, message bars and toasts. The parent text color differs from the overridden foreground tokens so inheritance and explicit token use can be checked separately.

In `tools/reference`, run `node focus_tokens.cjs`. From the repository root run `python -B tools/focus_tokens.py <cli> git <reference-directory>` using the printed directory. The [focus example](../examples/themes/src/FocusTokens.rv) checks `--colorStrokeFocus2` against computed React focus styles, then uses Tab to check the native focus target, color and geometry before and after restoring the default theme. Transient node IDs are recorded separately. Full visual parity requires a separate comparison.

Run `node surface_themes.cjs` in `tools/reference`, then `python -B tools/surface_themes.py <cli> git <reference-directory>` at the repository root. The [surface example](../examples/themes/src/Surfaces.rv) switches from a custom palette to the default and back. It checks foregrounds, fills, edges and modal backdrops against computed React colors and verifies that layout stays fixed and the restored images match. A curved edge or a nearby shadow can change the painted pixel. Keep those differences in the report and inspect the same pixels in Chrome before attributing them to a token.

Run `node foreground_themes.cjs` in `tools/reference`, then `python -B tools/foreground_themes.py <cli> git <reference-directory>` at the repository root. The [foreground example](../examples/themes/src/Foregrounds.rv) gives different colors to tokens with identical defaults. It tests navigation, tabs, tags, an info button, a teaching header and a tree. Check the tree row and its disclosure separately at rest, on hover and while pressed. The portal header uses its own coordinate system. This test covers the contents of the header only, with popup placement scored separately.

Run `node nav_tokens.cjs` in `tools/reference`, then `python -B tools/nav_tokens.py <cli> git <reference-directory>` at the repository root. The [navigation example](../examples/themes/src/NavTokens.rv) switches from custom colors to standard colors and back. Check both halves of the split item while pressed, the static item on hover, the visible selection stripe and its clipped counterpart in the drawer. Each run also scores the full viewport.

Run `node strokes.cjs` in `tools/reference`, then `python -B tools/strokes.py <cli> git <reference-directory>` at the repository root. The [border example](../examples/themes/src/Strokes.rv) checks slider rails and thumbs, a color area, a bordered image, and tags with neutral, disabled and brand strokes. The page runs offline. The remote transparency texture is unavailable. Compare translated thumbs by their painted bounds and keep layout bounds for the other slots.

### RBadge

Use `<RBadge appearance="tint" color="success">Ready</RBadge>` for noninteractive status text. The default is filled, brand, medium and circular. The [consumer](../examples/badges/src/App.rv) covers the 32 appearance and color pairs, all six sizes in three shapes and the default. Use the `#icon` slot for an optional leading icon, or set `icon-position="after"` for a trailing icon. The 16 additional samples cover both orders, an icon alone and text alongside an icon. Forced colors remain unverified.

From `tools/reference`, run `node badge-css.cjs --check` to verify the palette against the installed React styles and theme tokens. Omit `--check` to regenerate it. Run `node badges.cjs`, then `python tools/badges.py <cli> <ruvis> <reference>` from the workspace root. The comparison reports pixels outside the badge regions separately and requires them to match exactly.

Avatar and badge palettes use the original Fluent token names. A nested provider inherits these values unless it selects a named theme. Without a token, the palette uses its web default. From `tools/reference`, run `node avatar-css.cjs --check`, `node badge-css.cjs --check` and `node identity_themes.cjs`. From the workspace root, run `python -B tools/identity_themes.py <cli> <ruvis> <reference>` using the directory printed by the last command. The [theme example](../examples/themes/src/Identity.rv) switches from custom to standard colors and back.

### RCounterBadge

Use `<RCounterBadge :count="unread"/>` to display an integer count. Zero hides the badge unless `show-zero` is true. Counts above `overflow-count` (default 99) display the limit followed by a plus sign. Default slot content takes precedence over the count. Set `dot` for a 6px indicator. The counter shares its appearance, color, size and shape with RBadge.

### RDivider

Use `<RDivider align-content="start">Status</RDivider>` for a named horizontal separator. Set `vertical` for a vertical separator or `inset` for 12px spacing at the ends. The default slot provides the accessible label. An empty divider omits the label reference. The [consumer](../examples/dividers/src/App.rv) covers both orientations and default, brand, subtle and strong appearances.

### RBreadcrumb / RBreadcrumbItem / RBreadcrumbDivider / RBreadcrumbButton

Use `RBreadcrumb` with an `aria-label` for the navigation landmark. Put each `RBreadcrumbButton` inside an `RBreadcrumbItem` and place an `RBreadcrumbDivider` between items. Set `:current="true"` for the current page. A current page button remains focusable and suppresses activation. Native `:disabled="true"` skips a button in the tab sequence. Size is inherited from the trail (`small`, `medium`, `large`).

The [default example](../examples/breadcrumbs/src/App.rv) uses Tab navigation. The [arrow example](../examples/breadcrumbs/src/Arrows.rv) sets `focus-mode="arrow"` for circular Left/Right movement, Home, End and remembered focus. For a [link destination](../examples/breadcrumbs/src/Links.rv), pass a nonempty `href`. The component renders an anchor and forwards its original click event. A current or disabled anchor drops its address and leaves the tab sequence. Space activates enabled breadcrumb links on release. A cancelled keyup suppresses the click. This behavior is local to the breadcrumb component. The [mixed example](../examples/breadcrumbs/src/Mixed.rv) combines links, decorative icons and buttons.

Set HTML `dir="rtl"` on an ancestor to reverse the divider and horizontal keys. Home and End continue to follow document order. See the [RTL keyboard example](../examples/breadcrumbs/src/ArrowsRtl.rv).

### RSkeleton / RSkeletonItem

Use `<RSkeleton aria-label="Loading profile">` around one or more `<RSkeletonItem/>` placeholders. The group exposes a busy progress bar without a numeric value. A standalone item is decorative. Use `shape="rectangle"` (full width), `square` or `circle` and set the logical size with `:size="40"` (default 16). Each item can override its group. Nested groups inherit animation and appearance and start fresh for shape and size. The [example](../examples/skeletons/src/App.rv) combines `wave` and `pulse` with `opaque` and `translucent`.

### RSpinner

Use `<RSpinner label="Saving" :delay="250"/>` when the duration is unknown. Give an unlabeled ring an accessible name with `aria-label`. The [size and placement example](../examples/spinners/src/App.rv) shows all eight sizes, from `extra-tiny` to `huge`. The default is `medium` (32px). Place text with `label-position="before"`, `after` (default), `above` or `below`. Use `appearance="inverted"` over a dark or brand surface. Reduced motion uses a slower rotation and a fixed tail. See the [delay example](../examples/spinners/src/Delay.rv) for mounting and cancellation.

### RProgressBar

Use `<RProgressBar aria-label="Transfer" :value="completed" :max="total"/>` for determinate progress. Omit the value for an indeterminate bar. A nonpositive maximum defaults to one. Values are clamped to the normalized range. Use `color` for brand, success, warning or error, `thickness="large"` for a 4px track and `shape="square"` for square corners. The indeterminate bar uses the brand color, sliding normally and pulsing when reduced motion is requested. The Gallery line goal updates from the textarea's native input event.

### RImage

Use `<RImage src="./bands.svg" alt="Palette" fit="contain" :width="48" :height="48"/>`. The path is relative to the caller. Use the native `load` and `error` events to observe resource changes. Fit modes include default, center, none, cover and contain. A non-default fit with neither dimension supplied uses the containing box. The [consumer](../examples/images/src/App.rv) also exercises intrinsic sizing, borders, shadows, rounded and circular shapes and recovery after a missing file.

### Button icons

Pass a decorative glyph through `#icon` on `RButton`, `RToggleButton` or `RCompoundButton`. The default position is before the text. Use `icon-position="after"` to reverse it. Provide an accessible name such as `aria-label` for an icon-only button. Regular and toggle buttons use 20, 20 and 24px glyphs across the three sizes. Compound buttons use 40px. Use a 1em SVG with a `currentColor` fill to follow the button state. See the [button icon example](../examples/button-icons/src/App.rv).

Icon-only `RButton` widths are capped at 24, 32 and 40px. The [45px target example](../examples/button-icons/src/Targets.rv) sets `width`, `max-width` and `height` together using the caller's `.page .actions > .target` selector. The medium glyph stays at 20px. A standalone `RIcon` reserves 1em. For a 21px glyph next to 14px text, set `:font-size="21"` on `RIcon` and size the SVG to fill its box.

### RSplitButton

`<RSplitButton menu-label="Save options" :expanded="open" @primary-click="save" @menu-click="toggle">Save</RSplitButton>` composes two native buttons. Each component notification forwards the original `PointerEvent` from its own button. The caller supplies the expanded state and the content. When `menu-label` is omitted, the menu side references the primary button through `aria-labelledby`. Use `#icon` for the primary action, `#menuIcon` for the arrow, and `aria-label` for an icon-only primary action. See the [example](../examples/split-buttons/src/App.rv) and [name associations](../examples/split-buttons/src/Names.rv).

### Menus

Inside `RMenu`, the list gets its accessible name from the trigger via `aria-labelledby`. A standalone list uses its own `aria-label`. In accessibility checks, select by both name and role to distinguish a menu from its button or parent menu item.

Place a trigger caption in `RMenu`'s `#trigger` slot and an `RMenuList` with an accessible name in its default slot. `RMenu` uses `RMenuTrigger` for the menu button and `RMenuPopover` for the panel inside an anchored auto popover. This composition accepts trigger content. It does not clone a slotted button. Use `RMenuItem` for a command and `RMenuDivider` for a decorative separator. Arrow keys and character search include disabled items. Each character moves focus to the next caption starting with that letter, wrapping at the end. For example, pressing C twice cycles between Copy and Clone even when Clone has the accessible name Duplicate. See the [keyboard example](../examples/menus/src/Search.rv). For a [submenu](../examples/menus/src/Nested.rv), place another `RMenu` in the list. The same trigger slot becomes a menu item. The [provider direction](../examples/menus/src/PopupDirection.rv) sets the opening side even if the trigger has a local `dir`. In LTR, the main popup aligns its left edge with the trigger and Right opens a submenu on the right. In RTL, the main popup aligns its right edge with the trigger and Left opens a submenu on the left. The opposite arrow or Escape returns to the parent item. Moving between the trigger and its panel cancels delayed closure. The hover delay defaults to 500 ms. Item listeners receive the native click. See the [example](../examples/menus/src/App.rv).

[Menu item slots](../examples/menus/src/Details.rv) share one layout across commands, checkboxes and radio items. Use `#icon` for a 20px icon, `#subText` for the second line and `#secondaryContent` for a trailing hint. Showing a shortcut does not register a key binding. Set `:has-icons="true"` or `:has-checkmarks="true"` on `RMenu` to reserve a column across rows. `RMenuList` can override either flag, including explicit false. Text participates in the accessible name unless marked `aria-hidden="true"`. Supply `aria-label` to override it.

Place two RMenuItem commands in [RMenuSplitGroup](../examples/menus/src/Split.rv)
to share a row. Give the group an accessible name. Left and Right
move between the commands without wrapping. At the leading edge,
the parent menu can handle the key to return from a submenu.
See [nested navigation](../examples/menus/src/SplitNested.rv) and
[a command with a second line](../examples/menus/src/SplitMultiline.rv).
For a [split submenu trigger](../examples/menus/src/TriggerPairColumn.rv),
a subtitle on the first action centers the second action vertically.
Wrapping the title alone keeps both actions at the same height.

For [two ordinary commands](../examples/menus/src/SplitCaptionColumn.rv),
a subtitle on the second command centers that command vertically. A subtitle
on the first command alone leaves the second stretched. When the second
command opens a submenu, its own subtitle does not change the alignment.

[Split links](../examples/menus/src/SplitLinkColumn.rv) shows pairs with
`RMenuItemLink`. Two links share the same divider and compact second
action as two commands. In a mixed pair the link and command each start
their own element type, so both grow equally and neither draws a divider.

Wrap related commands in [RMenuGroup](../examples/menus/src/Groups.rv) and put one `RMenuGroupHeader` first. Its text names the group through `aria-labelledby`. Keyboard navigation skips the header and continues across groups.

The [grouped submenu layout example](../examples/menus/src/PopupGroup.rv) omits the heading to measure two adjacent commands. Open Share with the provider's direction key, then move down and back up. The focus ring crosses the shared edge while the text stays in its original paint order. Keep the row at its default stacking level.

To [keep a menu open](../examples/menus/src/Persist.rv), set
`:persist-on-item-click="true"` on RMenu. A command, link or radio item
inherits the nearest menu's setting. By default it closes the menu.
Checkboxes and switches stay open by default. Set an item's
`:persist-on-click` to `true` or `false` to override its default.
The [mixed example](../examples/menus/src/PersistChoices.rv) shows how
a choice can update its group and close the menu in one activation.
In a submenu, the activated item's policy applies to the open ancestor menus too.

The [long submenu](../examples/menus/src/PopupChild.rv) tries the provider's preferred side and then the opposite side, each at the top, center and bottom of the trigger. It also considers centering above the trigger. The selected side determines the entrance motion. The provider still determines which arrow keys open and close the submenu.

When the viewport changes during entry, the open submenu reads the selected placement from its dialog. It updates the two slide offsets without changing the animation name. A change from a side placement to the top therefore preserves the fade and the elapsed time. Closing the menu cancels the viewport subscription.

Root menus try the start and end edges below the trigger, then the same two edges above it. The provider defines start as left in LTR and right in RTL, even when the trigger overrides its local direction. See the [corner example](../examples/menus/src/PopupCorners.rv).

Root menus use the same viewport subscription and read the selected side from the dialog after layout. A vertical flip changes the starting offset while retaining the running animation. Changing only the horizontal alignment preserves the slide direction. The [resize example](../examples/menus/src/PopupResize.rv) covers both normal and reduced motion.

Use [RMenuItemCheckbox and RMenuItemRadio](../examples/menus/src/Choices.rv) for named choices. Give each item a `name` and a `value`. On `RMenu`, pass a vector of (group, value) string pairs to `:default-checked-values` for initial selection or `:checked-values` for [controlled selection](../examples/menus/src/Controlled.rv). An empty controlled vector clears the selection. Listen for `@checked-value-change` with a group name and its proposed `Vec<String>` of values. The parent can accept or reject the proposal. With the default settings, a checkbox keeps the menu open and a radio item closes it even when the value was already selected. An explicit item `:checked` overrides the group display. Native clicks still bubble.

[RMenuSubTrigger](../examples/menus/src/SubTrigger.rv) exposes the legacy trigger separately. Fluent uses MenuTrigger with MenuItem for this role. Use `label` for its accessible name and fallback caption, the default slot for visible content and `#submenuIndicator` for a custom arrow. An uncancelled click requests `true` through `v-model`. With no binding the item remembers expansion locally. The trigger alone does not mount a popup. Use a nested `RMenu` to own the panel, hover timer and focus routing.

The [submenu label example](../examples/menus/src/SubmenuLabelColumn.rv) combines `#icon`, `#content`, `#subText` and `#secondaryContent`. An explicit `#content` takes precedence over the default caption. The underlying menu item reserves space for `#checkmark` and keeps the mark hidden on a plain trigger.

With [nested menus](../examples/menus/src/PopupTriggerDetails.rv), use
`#trigger` for the title and the default slot for the popup list. Both levels
accept `#icon`. The top-level button accepts `#menuIcon`. The nested item
accepts `#checkmark`, `#subText`, `#secondaryContent` and `#submenuIndicator`.
Omit the last slot for the built-in arrow that follows the provider direction.

[RMenuItemSwitch](../examples/menus/src/Switches.rv) uses the same named selection and `menuitemcheckbox` role as RMenuItemCheckbox. Its indicator is part of the item and has no separate tab stop. Keep a `name` and a `value` on each switch. Supply `#switchIndicator` for custom indicator content. The [controlled example](../examples/menus/src/ControlledSwitches.rv) handles updates in the parent. The [multiline example](../examples/menus/src/SwitchDetails.rv) combines an icon, a subtitle and a shortcut with the trailing switch.

The panel fades in and moves 10 CSS pixels over 400 ms, or 1 ms with reduced motion. The animation follows the requested bottom or right placement. Automatic flipping at viewport edges needs separate validation.

### RMenuButton

Use `:disabled-focusable="true"` to keep a disabled trigger in the tab order.
It takes precedence over `disabled`. An expanded outline reserves a 3px
border on each side. The [expanded button example](../examples/menus/src/ExpandedButtons.rv)
shows the resulting line breaks and icon positions in both directions.

Use `<RMenuButton :expanded="open" @click="toggle">Actions</RMenuButton>` as a controlled trigger. The parent owns the open state, content and focus policy. The underlying button forwards its native click and exposes `aria-expanded`, which defaults to false. Use `#icon` for a leading glyph and `#menuIcon` to replace the trailing chevron. Without a caption, provide `aria-label`. A leading glyph alone replaces the chevron. See the [menu button example](../examples/menu-buttons/src/App.rv).

### RCompoundButton

Use `<RCompoundButton secondary-content="New file" @click="create">Create</RCompoundButton>` for two lines of text. The default slot replaces `label` and `#secondaryContent` replaces the subtitle. Put a decorative icon in `#icon` and use `icon-position="after"` to place it after the text. The accessible name combines both lines unless overridden by `aria-label`. A click handler receives the native `PointerEvent`. A disabled button skips Tab. Set `:disabled-focusable="true"` to retain focus while preventing activation. See the [example](../examples/compound/src/App.rv).

### RIcon

Pass an SVG with 100% width and height and a `currentColor` fill through the default slot of `RIcon`. Use `:font-size="24"` and `primary-fill="#0f6cbd"` to override inherited font size and color. A nonempty `title` takes precedence over `aria-label`. An unnamed glyph is decorative. Put actions on an enclosing button or link. See the [example](../examples/icons/src/App.rv). This wrapper targets `@fluentui/react-icons` and counts separately from the React component package.

### RPresenceBadge

Use `<RPresenceBadge status="away" size="medium" :out-of-office="true" aria-label="Morgan is away"/>` for a person’s status. The default is `available` at 16px. Six sizes from `tiny` through `extra-large` have diameters of 6, 10, 12, 16, 20 and 28px. Use `#icon` to replace the decorative glyph. The outer image takes its name from `aria-label` or an English status description.

The built-in paths come from Microsoft’s `@fluentui/react-icons` 2.0.344 under the [original MIT license](../crates/rufluent/licenses/fluent-icons.txt).

### RAvatar

Set `status="available"` to overlay a presence badge. Its size follows the avatar. The `badge` slot can supply custom content.

Use `<RAvatar name="Ada Lovelace" :size="40" color="colorful"/>`. Set `image` for a photo, `initials` to override the generated initials and `id-for-color` for a stable color key. Supply an accessible name through `aria-label` when the visible identity is insufficient.

### RPersona

Use `<RPersona name="Ada Lovelace" secondary-text="Engineering"/>`. The primary line uses the name unless you supply `primary-text` or the `primaryText` slot. Add `tertiary-text` and `quaternary-text` for more lines. Use `text-position="before"` or `"below"` to change the default trailing text placement. Use `text-alignment="center"` to center the group. The six sizes run from extra-small to huge and default to medium.

For a status badge in place of the avatar, supply `presence-only status="available"`. Set `avatar-label` to override the accessible name of either image. For an overlay, use `<RPersona name="Grace Hopper" status="away"/>`. The image name includes the status unless you override it. The `secondaryText`, `tertiaryText` and `quaternaryText` slots override their corresponding text props. For example, `<template #secondaryText>Engineering</template>` adds a second line without a prop.

Supply a local photo through `image`. Use `#badgeIcon` to replace the glyph while keeping the presence badge and its status. For example, the [photo fixture](../examples/personas/src/Photos.rv) uses an SVG with a square viewBox and a CSS size of 100% in both dimensions. The status sits at the bottom right in left-to-right contexts and at the bottom left under `dir="rtl"`. The photo retains its original orientation.

### RField

Wrap one RInput or RTextarea in `<RField label="Alias" hint="Letters only" :required="true" :validation-message="message">`. The field supplies label and description references to the editor. The validation message precedes the hint in the description. An explicit `:required="false"` on the editor overrides the field default. Use `orientation="horizontal"` to place the label beside the control. Bind v-model and native event listeners directly to the editor.

### RCheckbox

Use `<RCheckbox label="Notify team" v-model:checked="notify"/>` with a Boolean. Omit the binding for local state and use `:default-checked="true"` to start checked. A bound `:checked` remains controlled until the parent accepts an `@update:checked` request. Use `:default-indeterminate="true"` for an initially mixed checkbox or bind `:indeterminate` to manage the mixed state separately. This mirrors the two Boolean properties on an HTML checkbox. Set `size="large"`, `shape="circular"` or `label-position="before"` as needed. Provide `aria-label` without a visible label.

Both native input and change listeners receive Event. A canceled click restores the previous checkbox state and fires neither event. The browser comparison records the React callback separately because it can observe an attempted toggle even when the click is canceled.

### RRadioGroup and RRadio

Group options with `<RRadioGroup aria-label="Format" v-model:value="format">` and give each RRadio a distinct string value and a label. Without a binding, use `default-value` to select an initial option. Omitting a default leaves every option unselected, even when an option has an empty value. Use `layout="horizontal"` for a row, or `layout="horizontal-stacked"` to place labels below the indicators.

The group provides its name, selection, layout and disabled and required states to options. An explicit option prop takes precedence. The native change event bubbles from the input. A controlled parent can accept or reject the separate `@update:value` request.

### RSwitch

Use `<RSwitch label="Auto sync" v-model:checked="sync"/>` for two-way updates. To keep the state local, omit the binding and set `:default-checked="true"` for an initially enabled switch. Supply an accessible name with `aria-label` when omitting the visible label.

The checkbox exposes the switch role. Its native input and change events bubble independently of the component's `@update:checked` request. A parent can reject the request by retaining its bound value. Use `disabled-focusable` to keep an unavailable switch in the Tab order. The `indicator` slot replaces the decorative thumb.

### RSelect

Use `<RSelect label="Format" v-model:value="format">` with native `<option>` children. Use `default-value` for local selection. Omitting the default allows native initial selection. An explicit empty string selects the option whose value is empty.

Set `:select-tab-index="-1"` to skip the inner select during sequential keyboard
navigation while keeping it available for explicit focus. Bind an `i32` and switch
to `0` to restore its place in Tab order. Omit the prop for the native default.
Use `disabled` to prevent interaction. See [Tabs.rv](../examples/selects/src/Tabs.rv).

Run `node select_tabs.cjs` in `tools/reference`, then run
`python -B tools/select_tabs.py $cli $renderer $reference` in the workspace root
with the printed reference directory. Append `--recheck <capture>` for offline replay.

Observe native `input` and `change` with an `Event` handler. Read the attempted value from `event.target().value`. A controlled parent can retain its bound value when receiving `@update:value`. In the example, the outer listener sees input, then the component update request, then the bubbling change event.

### RSpinButton

Bind a numeric value with `<RSpinButton label="Hours" :min="0" :max="8" :step="0.25" v-model:value="hours"/>` and a Rust `hours: f64` field. For local state, use `default-value`. The default is zero. Use `step-page` for a separate Page Up and Page Down interval. The step determines rounding precision unless you supply `precision`.
For exponential step sizes, Fluent counts fractional digits in the printed mantissa.
For example, `1e-7` infers zero places and `1.25e-7` infers two. Set `:precision="7"`
to keep steps of one ten-millionth. Nonzero magnitudes below `1e-6` or at least
`1e21` use exponential notation in the numeric editor. A custom display string is preserved.

Run `node spin_precision.cjs` in `tools/reference`, then use the printed directory as
`$reference` for `python -B tools/spin_precision.py $cli $renderer $reference` at the
workspace root. Append `--recheck <original-output-directory>` to reuse a trace.

For a formatted editor, bind both `:value` and `:display-value`. Handle `@update:display-value` with a Rust `String` parameter for text commits and `@update:value` with an `f64` parameter for numeric steps. The parent decides how to interpret or reject the text. See `examples/spins/src/Measurements.rv` for both paths.

Hover and press feedback applies to enabled step buttons. Holding an arrow or page key highlights the corresponding button until key release or loss of focus. Disabled buttons keep their muted color.

An uncontrolled editor with a number ignores `display-value`. With `default-empty`, it shows that text until the first number is committed. Omitting the initial value gives zero. Numeric edits accept a leading finite decimal, including an exponent. For example, `3.5 kg` yields `3.5` before rounding and `3,5` yields `3`. Use a controlled formatter to handle locale-specific input.

The editor keeps draft text until Enter or blur. Escape restores the last committed value. Arrow keys step within the bounds. Home and End use the corresponding bound when present. The two pointer buttons are outside sequential focus. The parent can reject an update by retaining its bound value. Holding a step button starts repeating after 300 ms and accelerates. While the pointer stays down, repeats can request the same bound again. Moving off the button or releasing it stops the timer. The React reference can continue after release over a newly disabled button. When the parent rejects a pointer request, the next press continues from the last proposed value. A request equal to the unchanged bound value emits nothing and leaves the proposal in place. Editing or changing props resets this pointer state. Escape restores the displayed text, but the raw aria-valuenow attribute can retain the draft until the bound number changes. When present, the accessible number is constrained by the bounds.

Each press keeps its initial step, precision and limits for repeat requests. A parent update can change the starting value for the next tick. The displayed value uses the current precision. If the range narrows while the button is held, the buttons reflect the new range immediately, but the next press is the first to use it for stepping. A controlled parent can reject requests outside the new range.

The [precision example](../examples/spins/src/HoldPrecision.rv) changes the step or explicit precision at 150 ms. Run `node spin_hold_precision.cjs` in `tools/reference`, then pass its output directory to `python -B tools/spin_hold_precision.py $cli $renderer $reference` from the workspace root. The comparison includes release and a second press.

For editable spins, Page Up and Page Down cancel page scrolling. Arrow keys keep their native caret movement. A controlled editor waits for the parent. Its bubbling listener can still read the old value even when the parent accepts the step.

Enable `text-commit` when the parent parses typed input. On Enter or blur, a changed draft goes to `@update:display-value` with whitespace and units intact. Clearing the text sends an empty string. The commit emits no additional numeric request. Update `:value` to accept the draft or keep the previous value to reject it. Steps still use `@update:value`. A local editor parses valid drafts for its own display. See the [text commit example](../examples/spins/src/Commit.rv).

The [key value probe](../examples/spins/src/KeyValues.rv) compares the default numeric mode and text commits against the same React key sequence. Each comparison exits with status 1 when differences remain.

```powershell
Push-Location tools/reference
try { $capture = node spin_key_values.cjs
    if ($LASTEXITCODE) { throw 'Chrome' }
    $web = (Resolve-Path $capture).Path
} finally { Pop-Location }
python -B tools/spin_key_values.py $cli $renderer $web
python -B tools/spin_key_values.py $cli $renderer $web --text-commit
```

Check direct blur, repeated commits, unit suffixes and rejected updates separately.

```powershell
Push-Location tools/reference
try {
    $capture = node spin_commit.cjs
    if ($LASTEXITCODE) { throw 'Chrome' }
    $web = (Resolve-Path $capture[0]).Path
} finally { Pop-Location }
python -B tools/spin_commit.py $cli $renderer $web
```

To distinguish a pending decision from a count of zero, use an explicit empty initial value.

```html
<RSpinButton label="Review team size" default-empty display-value="Pending" :min="3" :max="7"/>
```

The native value starts absent. With this range the first Arrow Up requests 4. Escape during an edit restores `Pending` until a number is committed. A controlled `empty` editor also exposes the supplied text as `aria-valuetext`. The local editor uses its visible text. See [the three initial states](../examples/spins/src/Pending.rv) and the Numbers page in Gallery.

When a typed value lies outside the bounds, the editor retains it. Its accessible number is clamped. The next step applies the range limits to its result. The corresponding button becomes disabled on reaching that bound.

A held step button accepts repeat requests until release, cancellation or
pointer exit. Releasing the initiating pointer stops the timer even if
an ancestor intercepts `mouseup`. The [release example](../examples/spins/src/Release.rv)
shows how to observe both events. If a repeat reaches the limit, the
disabled button still receives `pointerup`. The [boundary example](../examples/spins/src/Limits.rv)
records the requests and document capture separately.

Use `default-empty` to start an uncontrolled editor without a number. For controlled values, bind both `:empty="is_empty"` and `:value="amount"` and handle `@update:value`. The empty flag takes precedence because an omitted prop and an explicit `None` decode identically. The first pointer press from empty requests one step from the minimum (or zero), constrained to the bounds, without starting repeat. See `examples/spins/src/Empty.rv` for acceptance, rejection and reset.

When `aria-valuenow` is absent, native accessibility keeps the number absent. Chrome reports zero even when the minimum is three. The strict `tools/spin_empty.py` comparison retains this difference. The accessible text follows the visible editor contents while the authored `aria-valuetext` can still contain `Pending`. Locale-aware formatting remains open.

#### Browser-facing numeric snapshots

For a SpinButton from `tree` or `inspect`, pass the same node's raw `ariaValueNow` and range-adjusted `accessibleValueNow` to `SpinButtonAxValue::from_snapshot`. Check both keys exist before decoding nullable values. Inconsistent presence or a non-finite number returns `None`. Two explicit nulls produce a valid snapshot.

```rust
use rufluent::SpinButtonAxValue;

let missing = SpinButtonAxValue::from_snapshot(None, None).unwrap();
assert_eq!(missing.native(), None);
assert_eq!(missing.or_zero(), 0.0);
let price = SpinButtonAxValue::from_snapshot(Some("0.2"), Some(0.2)).unwrap();
assert_eq!(price.or_zero(), 0.2);
assert_eq!(price.chrome(), Some(0.20000000298023224));
```

Use `native()` to retain absence, `or_zero()` for a numeric fallback alone, or `chrome()` for Chrome 159's additional binary32 rounding. The last returns `None` on overflow. When the minimum is 3, an absent attribute projects to zero while an explicit empty attribute with native AX value 3 stays at 3. Keep these projections out of model updates, ARIA writes and platform accessibility. They do not change the editor or its accessible text.

For a single capture, append `--spin-ax $adapter` to `tools/spin_edit.py` or
`tools/spin_empty.py`. Use the executable built below. Combine this flag with
`--recheck $capture` and the original scenario flags to reuse an existing trace.
The new output directory contains the strict `report.json` and a separate
`spin-ax.json` with the native, defaulted and Chrome readings, reference hashes
and remaining assertion counts. The exit code still reflects the strict result.
Non-AX differences remain in all three counts.

After preparation, build the stream example with `cargo build --locked -p rufluent-spins --example spin_ax`. Append `--spin-ax PATH_TO_EXECUTABLE` to the [parity recount](parity.md) to compare both projections alongside the original result. The original checks determine the exit code. Add `--spin-ax-report` to save all readings, their positions in the traces and both converted values under `target/rust`.

Open `index.html` in the report directory to filter by group, theme, scale and missing values offline. Switch between difference views to compare each native reading, `or_zero`, `chrome` and the browser reference. The page embeds the report. Filters leave the original verdict and exit code unchanged.

In the saved file, `numericByGroup` shows the number of readings, absent pairs and differences in each mode for each fixture. Explicit zeros and empty strings count as present. `indexedRendererRevisions` identifies the renderer for each indexed suite. If these revisions differ, the report leaves `renderer` null.

To check just the SpinButton supplement, set `$index` to its pinned JSON index, `$replay` to the completed replay directory and `$adapter` to the Rust example executable. The report identifies its scope as `spin-supplement`. Each reading includes the raw attribute, native number, both projections and reference number. Exit 1 preserves strict differences. Exit 2 indicates an invalid command or evidence.

```powershell
python -B tools/parity_totals.py --spin-only --spin $index $replay --spin-ax $adapter --spin-ax-report
```

### RSlider

Use `--colorCompoundBrandBackground`, `--colorCompoundBrandBackgroundHover` and `--colorCompoundBrandBackgroundPressed` for the progress and thumb colors. The unfilled rail uses `--colorNeutralStrokeAccessible`. Ticks and the inner ring use `--colorNeutralBackground1`. Disabled sliders use neutral disabled colors. In `examples/sliders/src/Palette.rv`, Tab to the first slider and press Enter to switch the palette. The nested provider stays light. The example binds this shortcut.

Run `node slider_themes.cjs` in `tools/reference`. From the repository root, run `python -B tools/slider_themes.py <CLI> git <reference-directory>` to check both themes and scales in one host. Add `--recheck <native-directory>` for offline scoring.

Use `<RSlider label="Volume" :min="0" :max="10" :step="0.5" v-model:value="volume"/>` with a Rust `volume: f64`. For local state use `default-value`. The component starts at zero and clamps to the range, which defaults to 0 through 100. Set `size="small"` for the compact style or `:vertical="true"` to increase upwards. Set the horizontal width or vertical height using CSS. Supply an accessible label or place the slider inside a labelled RField.

The native range input owns keyboard and drag behavior. `@input` and `@change` receive the original DOM Event. Read its string value from `event.target().value.as_deref()`. The component sends the proposed number through `@update:value` during input. The Numbers page shares one value between a slider and a spin button. An explicit positive step draws repeating marks. The parity suite checks their physical positions before and after step changes. Forced colors remain unverified.

### RLink

Use `<RLink href="#typography" @click="open_type">View type scale</RLink>` for a destination and `<RLink @click="reset">Reset</RLink>` for an action. The first renders an anchor, the second a button. Both use the default slot. Set `appearance="subtle"` for neutral text or `:inline="true"` for a persistent underline. Use `:disabled="true"` to disable activation or `:disabled-focusable="true"` to keep the disabled control in keyboard navigation.

The click handler receives the original `PointerEvent`. In the Gallery, the handler calls `event.prevent_default()` before selecting a local page. The isolated example also cancels navigation. Automatic external navigation is not implemented in the current host.

## Tabs

Use `RTabList` with named `RTab` children. Each tab needs a unique string value and an accessible name. Supply an accessible name on the list.

```html
<RTabList aria-label="Project views" default-selected-value="Overview" @tab-select="select_view">
  <RTab value="Overview">Overview</RTab>
  <RTab value="Private" :disabled="true">Private</RTab>
  <RTab value="Timeline">Timeline</RTab>
</RTabList>
```

Set `appearance` on `RTabList`. The default `transparent` and `subtle` show an indicator along the selected edge. The `subtle` style also shades the hovered or pressed tab. Use `subtle-circular` for outlined selection or `filled-circular` for solid selection. Both circular styles omit the indicator and its transition. See [Appearances.rv](../examples/tabs/src/Appearances.rv). Capture keyboard and pointer references with `node tabs.cjs --appearances` and `node tabs.cjs --appearances --pointer`.

By default each unselected text tab reserves the width of its semibold label. This renders the default slot a second time in a hidden span. Use `:reserve-selected-tab-space="false"` on `RTabList` or `RTabListProvider` to render the label once. The width can then change on selection. See [Space.rv](../examples/tabs/src/Space.rv) for a live toggle and a list that keeps the default.

Use the named `#icon` slot for a decorative icon. Size its SVG to `1em` on both axes and use `currentColor` for state colors. Small and medium tabs use 20px icons, large tabs use 24px icons. For icon-only tabs, omit the default slot and supply `aria-label`. See [Icons.rv](../examples/tabs/src/Icons.rv) for both layouts.

The Rust handler `fn select_view(&mut self, value: String)` receives selection requests, including repeated selections. For two-way binding use `v-model:selected-value="view"` as in [Models.rv](../examples/tabs/src/Models.rv). Pass `selected-value` to control the selection from the parent. A request leaves that value unchanged until the parent updates it. Arrow keys move focus along the list axis. Enter and Space select. With `:select-tab-on-focus="true"`, clicking another tab can produce two requests, one for focus and one for activation. The parent owns the corresponding content.

Run `node tabs.cjs`, `node tabs.cjs --reentry` and `node tabs.cjs --pointer` under `tools/reference`. From the repository root run `python -B tools/tabs.py <cli> <ruvis-crate> <reference-directory>` for each output directory after preparing `rufluent` and `rufluent-tabs`. Repeat all three browser commands with `--icons` and pass the resulting directories to the same verifier.

For full motion, run `node tab_motion.cjs` and then `python -B tools/tab_motion.py <cli> <ruvis-crate> <reference-directory>`. Selection updates immediately. Only the indicator moves. It starts from the previous tab's position and size, then returns to the new tab's local origin using a 300ms transform transition. The pending hover line stays on its own tab. Reduced motion disables the transition.

## Accordion

```html
<RAccordion :multiple="true" :collapsible="true" @item-toggle="record">
  <RAccordionItem value="notes">
    <RAccordionHeader>Release notes</RAccordionHeader>
    <RAccordionPanel><span>Changes in this release</span></RAccordionPanel>
  </RAccordionItem>
</RAccordion>
```

Use a unique string value for each item in one accordion. Pass a getter returning `Option<Vec<String>>` to `:default-open-items` for initial values or `:open-items` for controlled selection. A single-select list takes the first default. The only open item stays focusable when it cannot collapse. A disabled item is skipped by Tab.

Handle `@update:open-items` with a method taking `Vec<String>` to accept a request. The `@item-toggle` handler takes the item value and requested list, as in `fn record(&mut self, value: String, items: Vec<String>)`. Neither notification replaces the native button click. Closed panels discard their contents. See [App.rv](../examples/accordion/src/App.rv) for sizes, trailing chevrons and controlled rejection, and [Lifecycle.rv](../examples/accordion/src/Lifecycle.rv) for nested accordions.

Use `size="small"`, `"medium"`, `"large"` or `"extra-large"` on the header. Set `expand-icon-position="end"` to put the chevron at the trailing edge. Supply a decorative icon with the `#icon` slot. The panel measures its contents on opening and returns to natural sizing after the transition. During collapse, `inert` immediately excludes descendants from focus and interaction. Replay `examples/accordion/src/Lifecycle.rv` with `examples/accordion/lifecycle.json` to check this behavior.

## Cards

Use `RCard` to group related content. Place `RCardPreview` directly inside the card for edge-to-edge media. Wrap it in a div to retain the card padding. The preview accepts a `#logo` slot. Use `#floatingAction` on the card for an independent action.

The nearest `RFluentProvider` places the logo at the bottom left and the floating action at the top right in LTR. In RTL it mirrors both corners. A local `dir` on the content can change text flow without moving these slots. [Corners.rv](../examples/cards/src/Corners.rv) shows all three combinations side by side.

```html
<RCard aria-label="Report" appearance="outline">
  <RCardHeader>
    <template #header><span>Quarterly report</span></template>
    <template #description><span>Finance team</span></template>
  </RCardHeader>
  <RCardFooter>
    <RButton @click="save()">Save</RButton>
    <template #action><RButton @click="share()">Share</RButton></template>
  </RCardFooter>
</RCard>
```

The header also accepts `#image` and `#action`. The footer puts `#action` at the trailing edge. See [the cards example](../examples/cards/src/App.rv) for horizontal layout, three sizes and four appearances.

For selectable cards supply an accessible name and either `:default-selected="false"` for local state or `:selected="value"` for parent control. Bind `@update:selected` to accept updates. `@selection-change` reports a requested boolean even if the parent leaves the value unchanged. Space on the checkbox produces matching requests from click and change. Use the requested value directly. See [Choice.rv](../examples/cards/src/Choice.rv).

With a `#floatingAction` slot, the card omits its selection checkbox. Keep the action keyboard accessible. A nested button in the Tab order handles its own click. A button with `tabindex="-1"` also triggers card selection, matching Fluent UI. See [Targets.rv](../examples/cards/src/Targets.rv).

## Popovers

```html
<RPopover aria-label="Report actions" positioning="below-start" size="small">
  <template #trigger>Report tools</template>
  <RButton @click="export_report()">Export report</RButton>
</RPopover>
```

Place the trigger label in `#trigger`. The wrapper composes `RPopoverTrigger` and `RPopoverSurface` with a native button and a nonmodal manual popover. The surface uses the supplied group name. Opening focuses the first enabled action. Escape restores trigger focus. A click on an outside button closes the surface and activates that button.

The default placement is `above-center`. Use `above-start` or `below-start` to align the panel with the inline start of the trigger. For side placement, `before-top` and `after-top` follow the provider direction. In RTL, `after-top` requests the left side. Use `left-start` or `right-start` to request a physical side. The sizes `small`, `medium` and `large` use 12, 16 and 20 CSS px of padding. Leave appearance unset for the default background or specify `inverted` or `brand`. See [the example](../examples/popovers/src/App.rv).

Use `:default-open="true"` for initial visibility. For parent control bind `:open="shown"` and handle `@update:open`. The component emits `@open-change` with the requested boolean even if the parent rejects it. Assigning a value from the parent does not emit a request. A rejected Escape leaves the mounted surface and focus intact. A rejected outside click allows the outside control to take focus. See [Controlled.rv](../examples/popovers/src/Controlled.rv), [Initial.rv](../examples/popovers/src/Initial.rv) and [Local.rv](../examples/popovers/src/Local.rv).

Use `:with-arrow="true"` to add an arrow and reserve 6 CSS px for small surfaces or 8 CSS px otherwise. The [arrow example](../examples/popovers/src/Arrows.rv) covers above-center and below-start alignment. The component measures the trigger and panel after opening and when props change. While the panel is open, it also tracks viewport changes. The arrow follows the resolved side and stays clear of the rounded corners. Resizing keeps the original entrance direction so the panel can switch sides without fading in again.

The [edge example](../examples/popovers/src/Edges.rv) covers vertical and horizontal flips in LTR and RTL. Open Options and widen the window from 600 to 800 CSS px to move its panel from left to right. Returning to 600 CSS px moves it back. Some edges in the inverted and brand entrance animations still differ from Chrome.

The [scroll example](../examples/popovers/src/Scroll.rv) places the triggers in separate scroll containers. Press Tab and Enter to open Details, then scroll its column until the button approaches the top. The panel flips below the button and the arrow moves to the top edge. Scroll back to restore the original position. Escape returns focus to Details. Repeat with Status to see right alignment in RTL. An open panel with an arrow listens for scroll events on the trigger's ancestors and releases the subscriptions on close.

## Tooltips

Bind the scoped slot to one trigger with `v-bind="trigger"`. Use `relationship="description"` to supplement the accessible name, `label` to name the control from the tooltip text, or `inaccessible` for redundant visual information. The default show and hide delays are 250 ms. Set `:show-delay` and `:hide-delay` in milliseconds. Escape dismisses the hint without moving focus. The [example](../examples/tooltips/src/App.rv) includes the inverted appearance and below-start placement.

```html
<RTooltip content="Save changes" relationship="description">
  <template #default="trigger">
    <RButton v-bind="trigger">Save</RButton>
  </template>
</RTooltip>
```

Use the optional `#content` slot for noninteractive formatted text. Keep a
plain-text equivalent in the required `content` prop so the trigger has its
accessible name or description even while the hint is closed. The hint
follows the provider direction and wraps long words within its 240px limit.
For interactive content use a popover. The [direction example](../examples/tooltips/src/Direction.rv)
pairs two [columns](../examples/tooltips/src/HintColumn.rv) with opposite
reading directions. Tab through the triggers and press Escape to dismiss
the hint without moving focus.

Add `with-arrow` to point to the trigger. The gap from the trigger to the
tooltip box increases from 4 to 10 CSS pixels. The arrow uses the side
where the hint opens, including a flip below a trigger near the top of
the window. Try the [arrow example](../examples/tooltips/src/Arrow.rv)
with Tab. It also shows inverted colors, RTL `below-start` and
`right-start`. An open arrow also follows viewport changes and scrolling
on the trigger's ancestors. Closing the hint releases these subscriptions.

In the [reflow example](../examples/tooltips/src/Reflow.rv), press Tab to
focus Share. Scroll the left pane until the button approaches the top.
The hint moves below it. Scroll back, press Escape and Tab to Save.
Widen the window from 600 to 800 CSS pixels to move the hint to the
right of Save. Narrow it again to restore the original side.

Bind `:visible="shown"` with `@update:visible` to accept or reject visibility changes. `@visible-change` receives the requested boolean even when the parent declines. Direct prop updates are silent. The [controlled example](../examples/tooltips/src/Controlled.rv) uses 80 ms to show and 120 ms to hide. The [switching scenario](../examples/tooltips/src/Switch.rv) records both the new tooltip opening and the previous tooltip closing.

## Inline drawers

Place an end drawer after the workspace in a flex row. Use a column for bottom placement. The parent owns `open`, initially false. Small, medium and large request 320px, 592px and 940px. Full uses the viewport width or the container height at the bottom. Flex sizing can shrink the drawer.

The [drawer example](../examples/drawers/src/App.rv) includes navigation and a title with an `#action` slot. Keep a control outside to reopen the drawer. Exit completion unmounts the slot by default. Set `:unmount-on-close="false"` to preserve child state as in the [lifecycle example](../examples/drawers/src/Lifecycle.rv). In the Gallery, select Cards and then Report details.

## Modal dialogs

```html
<RDialog>
  <template #trigger>Open report</template>
  <RDialogSurface>
    <RDialogBody>
      <RDialogTitle>Save changes?</RDialogTitle>
      <RDialogContent>The report has unsaved changes.</RDialogContent>
      <RDialogActions>
        <RDialogTrigger>Cancel</RDialogTrigger>
        <RDialogTrigger appearance="primary" @click="save()">Save</RDialogTrigger>
      </RDialogActions>
    </RDialogBody>
  </RDialogSurface>
</RDialog>
```

The optional `#trigger` slot supplies the opening button. Omit it for an [initially open dialog](../examples/dialogs/src/Triggerless.rv) with `:default-open="true"` or when the parent controls visibility externally. Each surface provides a unique ID for its level-two title. The modal takes focus and keeps Tab and Shift+Tab within its actions. Inside the surface, a dialog trigger requests closure after the click handler runs, unless the handler cancels the click. Escape and action buttons return focus to the opener if one had focus. A dialog opened on mount with no previous focus leaves focus empty on dismissal. Dismissing via the backdrop clears focus.

Use the [title action slot](../examples/dialogs/src/TitleAction.rv) for an optional control alongside the heading. Only the heading labels the dialog. A close trigger in this slot precedes the footer actions in the focus order.

```html
<RDialogTitle>
  Save changes?
  <template #action><RDialogTrigger>Close</RDialogTrigger></template>
</RDialogTitle>
```

`RDialogActions` defaults to `position="end"`. Use a [second group](../examples/dialogs/src/Actions.rv) with `position="start"` for actions such as Help. Place the start group first in the template to keep keyboard navigation in reading order. For a [single group](../examples/dialogs/src/Fluid.rv), `:fluid="true"` makes all grid columns available while preserving the chosen alignment.

At viewport widths up to 480 CSS px, dialog actions stack and stretch to the available width. At heights up to 359 CSS px, the surface handles vertical overflow. The dialog stays mounted during resizing.
At that height, the wider transparent border and reduced padding follow the inline end of the provider. Set `dir="rtl"` on `RFluentProvider` to put them on the left. See `examples/dialogs/src/ResizeRtl.rv`.

The dialog surface scales between 85% and full size while the surface and backdrop fade. Opening and closing take 250 ms, or 1 ms with reduced motion. After a close request is accepted, the modal and its focus scope remain mounted until the backdrop finishes exiting. A controlled parent can [reopen during exit](../examples/dialogs/src/Interrupt.rv) without losing the current dialog. Keep the component mounted and change `:open` to allow the exit to finish.

Run `python -B tools/dialog_motion.py $cli $renderer $recording` with a capture from `node dialog_motion.cjs` in tools/reference. To check an interrupted exit, run `& $cli test -p rufluent-dialogs examples/dialogs/src/Interrupt.rv --engine native --scenario examples/dialogs/interrupt.json --ruvis-path $renderer --motion no-preference`.

Use `modal-type="alert"` for an [alert dialog](../examples/dialogs/src/Alert.rv). It shares the modal layout and exposes the `alertdialog` role. A backdrop click clears focus and keeps the alert open without sending a close request. Tab restores focus to the first action. With focus inside, Escape can request closure. The [mode example](../examples/dialogs/src/Modes.rv) changes the role while preserving focus and the title association.

For [parent control](../examples/dialogs/src/Controlled.rv), bind `:open` and handle `@update:open`. The separate component event `@open-change` reports the requested boolean and one of `triggerClick`, `escapeKeyDown` or `backdropClick`. The [nested example](../examples/dialogs/src/Nested.rv) keeps each level independent.

## Modal drawers

Place [ROverlayDrawer](../examples/drawers/src/Overlay.rv) between the launch button and the next control in source order. Bind `:open` and handle `@update:open`. Supply one `RDrawerHeaderTitle` to name the dialog. Its action slot is outside the heading. The body scrolls independently of the header and footer.

The default position is the inline start edge. Use `position="end"` for the opposite edge or `position="bottom"` for a bottom sheet. Small, medium and large request 320, 592 and 940 CSS pixels respectively, capped at the viewport. Full fills the viewport.

[RDrawer](../examples/drawers/src/Controlled.rv) defaults to the overlay implementation. Set `drawer-type="inline"` for an inline panel. The modal emits `update:open(false)` followed by `open-change(false, reason)` on Escape or backdrop click. Reasons are `escapeKeyDown` and `backdropClick`. To reject dismissal, leave the bound value unchanged. Closing from an action inside the panel is a direct parent update.

Closing clears focus. With `tab-origin="end"`, the next Tab or Shift+Tab moves to the last eligible control, which is After in the [overlay example](../examples/drawers/src/Overlay.rv). The host reproduces the final focus position without creating portal sentinel elements. Overlay animation, non-modal presentation and custom mount targets remain outside the verified scope.

## Message bars

Run `cargo run --locked -p rufluent-messages` after preparing the kit and
the example. The [example](../examples/messages/src/App.rv) uses
`RMessageBarGroup` for the list and supplies the vertical spacing in CSS.
Use one `RMessageBarTitle` inside `RMessageBarBody` to name each group.
The optional `RMessageBarActions` provides small buttons by default.
Explicit button sizes take precedence. Bind native `@click` on each button.
The consumer controls dismissal and retry.

The default intent is `info`. Other intents are `success`, `warning` and
`error`. Use `shape="square"`, `layout="multiline"`, the decorative
`#icon` slot or `:hide-icon="true"` to change the presentation. Built-in
glyphs retain the [Fluent icons license](../crates/rufluent/licenses/fluent-icons.txt).

On mount and on a change of politeness, the component requests an
announcement from the body and actions. Information is polite, other
intents assertive. Override with `politeness="polite"` or `"assertive"`.
Multiple requests in the same frame can replace one another. A native
request does not verify what a particular screen reader speaks.

The default `layout="auto"` uses a border-box observer and the width needed
by the single-line content. The actions move below the text when space runs
out. Use `layout="singleline"` or `layout="multiline"` to pin the layout.
See [the message bar consumer](../examples/messages/src/App.rv).

## Scoped themes

Import `RFluentProvider` from `rufluent::views`. When you omit `theme`, the
outermost provider follows the system light or dark preference using the Web
palette. A nested provider inherits all 459 CSS custom properties, including
local overrides on an intervening container. Setting only `dir="rtl"` changes
direction while keeping those colors. A named theme defines the full set
again on that wrapper. Descendants can use `var(--colorBrandBackground)`.

In the [nested example](../examples/themes/src/Nested.rv), the first two rows
use `webDark`, including the RTL row. The third row explicitly selects `webLight`.
Use one of `webLight`, `webDark`, `teamsLight`, `teamsDark`, `teamsLightV21`,
`teamsDarkV21` and `teamsHighContrast`.

```html
<RFluentProvider theme="teamsDark">
  <RButton appearance="primary">Save</RButton>
  <RHighContrast><RButton>Review</RButton></RHighContrast>
</RFluentProvider>
```

`RTheme` forwards the same theme choice. `RHighContrast` selects
`teamsHighContrast` locally. These legacy names cover the wrapper use case.
The [consumer](../examples/themes/src/App.rv) exercises live changes.
The visual checks cover provider text, background, brand swatches and
standard, primary and disabled buttons. Components still using literal
colors or system preference rules need separate migration.

The [choice example](../examples/themes/src/Choices.rv) keeps a purple button
palette and gives selected controls a copper palette. Set the CSS custom
properties on a container inside the provider. Changing `--colorBrandBackground`
alone leaves the compound colors unchanged.

| Theme property | Used for |
| --- | --- |
| `--colorCompoundBrandBackground` | Checked checkbox fill and active switch track |
| `--colorCompoundBrandStroke` | Mixed checkbox and selected radio outlines |
| `--colorCompoundBrandForeground1` | Mixed mark and selected radio dot |
| `--colorNeutralForegroundInverted` | Check mark and active switch thumb |

Define the `Hover` and `Pressed` variants for each compound color as well.
For instance, use `--colorCompoundBrandBackgroundPressed` while pressing.
Nested providers without a named theme inherit the compound colors. Outside a provider these
controls fall back to the web light and dark colors.

## Static tables

Run [the table example](../examples/tables/src/App.rv) with an
`RFluentProvider` ancestor. It supplies the theme variables for foreground,
separators and hover. Give the table an accessible name with `aria-label`.
Use `RTableHeader` and `RTableBody` as direct children. Place
`RTableRow` inside each group, with `RTableHeaderCell` for column headings
and `RTableCell` for data. These render HTML table elements. A column
heading uses `scope="col"`. Static rows do not add Tab stops.

`size` defaults to `medium`. The `small` and `extra-small` choices reduce
cell heights. A long value can make a whole row taller. The fixed layout
uses first-row pixel widths and shares the remaining width equally.
Keep the same number of cells in each row. Tests cover collapsed row
separators. For pointer and keyboard column resizing, see [Resize.rv](../examples/tables/src/Resize.rv). Spanning cells remain outside the verified scope.

### Sorting

In the [sortable example](../examples/tables/src/Sort.rv), the table sets
`:sortable="true"` and the Modified header overrides it with
`:sortable="false"`. You can also enable a single column. Each enabled
header contains a native button. Enter, Space and pointer activation
bubble a click to the header. The consumer sorts its own rows and passes
`sort-direction` back as `ascending` or `descending`. Clear it on the other
columns. An enabled column without a direction exposes `aria-sort="none"`.
A disabled sorting option leaves the attribute absent and the header
outside the tab order. Use `#sortIcon` to replace the decorative arrow.

```html
<RTableHeaderCell :sortable="true" :sort-direction="file_direction" @click="sort_file()">
  File
</RTableHeaderCell>
```

The example keeps its two rows in Rust state and sorts them only on
activation. The gallery demonstrates this under **View notifications**.
The arrows retain the [Fluent icons license](../crates/rufluent/licenses/fluent-icons.txt).

### Cell layout

In [Layout.rv](../examples/tables/src/Layout.rv), put the main text in
the default slot, an icon in `#media` and supporting text in
`#description`. The primary appearance uses semibold main text and
24px media. Other media inherit a 20px or 16px font size from the
cell layout depending on table density. Use a CSS size of 1em for icons
that should follow it. Set `truncate` to ellipsize the main line.
The full text remains available in the cell name. [Avatars.rv](../examples/tables/src/Avatars.rv)
uses an avatar in the media slot. Medium, small and extra-small tables
supply 32px, 24px and 20px respectively. An explicit avatar size takes
precedence. The main and description slots are outside that provider.

### Row actions

Place `RTableCellActions` alongside a cell's text, as in
[Actions.rv](../examples/tables/src/Actions.rv). The buttons remain
in the tab order. Hovering the row or moving keyboard focus into it
reveals them. Set `visible` for a persistent action. The container
is positioned at the right edge and vertically centered.
Allow enough space for its contents. In the gallery, use **Tab** to reach a Choose button, then **Enter** or **Space** to choose a recent file.

### Selecting rows

In [Selection.rv](../examples/tables/src/Selection.rv), put an
`RTableSelectionCell` first in every row, including the header. It reserves
44px. Give each indicator a distinct `indicator-label`. The cell receives
the native click, including a click on the empty margin. Update the
consumer's state there and bind `checked`. Use `indeterminate` to represent
a partial selection in the header. Set `subtle` to reveal an unchecked
indicator on row hover or keyboard focus.

For a single choice, set `type="radio"` and bind all rows to one selected
value. An `invisible` radio header leaves its cell empty. The
[appearance example](../examples/tables/src/Appearance.rv) shows how to
bind row `appearance` to `brand`, `neutral` or `none` independently of
the indicator. In the Gallery, mark files with Space and use Choose to
identify one file separately. Marks belong to files across sorting.

## Toolbars

[The toolbar consumer](../examples/toolbars/src/App.rv) imports
`RToolbar`, `RToolbarGroup`, `RToolbarDivider` and `RToolbarButton`.
Give each toolbar an accessible name with `aria-label`. The toolbar's
`size` sets the horizontal padding. Standard command buttons default to
medium and subtle. Use `vertical` on the toolbar to stack groups and turn
the separator horizontally. The separate button `vertical` option places
an icon above the caption.

All four arrows wrap through enabled command buttons across groups.
Home and End reach the first and last. Tab leaves the toolbar. Returning
with Shift+Tab restores the last command. Enter and Space use the native
button click. In Gallery, open **Report details**, choose **View
notifications**, then use **Select files** and **Clear marks** below
the table. These buttons update the same marks as the row checkboxes.

### Toggle and radio commands

[Choices.rv](../examples/toolbars/src/Choices.rv) uses a pair of
`RToolbarToggleButton` commands and an `RToolbarRadioGroup` containing
`RToolbarRadioButton` commands. Assign a nonempty `name` and `value`
to each selectable command. Commands with the same name share one
selection. Reserve these pairs for selection commands. The group
supplies the accessible label, while the name determines which values
are mutually exclusive.

For local selection, return a `Vec<(String, String)>` of name and value
pairs from a getter and bind it to `:default-checked-values`. For a
controlled toolbar, bind `:checked-values` instead. An empty vector
keeps the toolbar controlled. A `@checked-value-change` listener receives
the name and proposed `Vec<String>` for that group. Repeating Enter on a
selected radio proposes the same value again. The consumer can reject
the request by leaving its bound values unchanged. In the example,
activating Draft twice leaves it unpressed and logs two requests.

## Tags

The [tag example](../examples/tags/src/App.rv) keeps a history of requests.
Use `RTag` for a label and set `dismissible` for a remove button.
For independent actions put `RInteractionTagPrimary has-secondary-action`
and `RInteractionTagSecondary aria-label="Remove"` inside `RInteractionTag`.
Give each actionable tag a unique value. The secondary name includes the
primary text, for example “Emma Remove”.

Set `selectable` on `RTagGroup` to enable selection. Use
`default-selected-values` for initial local values or `selected-values`
for parent control. Both `@tag-select` and `@dismiss` pass the tag value.
The parent removes items. The Gallery uses a conditional template to do this.
Arrow keys move among enabled buttons. Home and End reach the ends.
Delete and Backspace request dismissal on a removal button.

[Removal.rv](../examples/tags/src/Removal.rv) demonstrates actual dismissal,
a disabled group and the next Tab stop after the last button disappears.
[Compact.rv](../examples/tags/src/Compact.rv) compares small and extra-small
split tags. Run the removal scenario from the workspace root with
`ruvue test -p rufluent-tags examples/tags/src/Removal.rv --scenario examples/tags/removal.json --engine native --ruvis-path ../Ruvue/vendor/ruvis/crates/ruvis`.

[Controlled.rv](../examples/tags/src/Controlled.rv) shows two groups.
The local group updates its own selection. The controlled group always
receives Cherry from the parent, so Date can gain focus and emit a
request without appearing selected.

## Information buttons and labels

[Information example](../examples/info/src/App.rv) uses a standalone
button and three label sizes. Set `aria-label` on a standalone button.
Use `html-for` on the label to keep its caption associated with the
editor. The adjacent information button has its own keyboard stop.

```html
<RInfoButton aria-label="About" info="About reports"/>
<RInfoLabel html-for="notes" info="Use Enter to add a line.">Meeting notes</RInfoLabel>
```

Enter and Space open the note. Escape returns focus to its button.
Tab moves on in source order. The [event example](../examples/info/src/Events.rv)
records `@open-change` notifications. Moving focus outside dismisses
the note silently. The note accepts plain text. Use
`:default-open="true"` to start open. To control a standalone button,
bind `:open` and handle `@open-change`. A controlled note stays open
when focus moves away until its parent updates the binding.
[Controlled example](../examples/info/src/Controlled.rv) shows how to
accept or ignore requests.

## Search box

Use [RSearchBox](../examples/search/src/App.rv) with a label or an
`RField` and bind a string with `v-model`. The shared editor CSS supports
small, medium and large sizes and outline, filled-darker, filled-lighter
and underline appearances. The example includes a disabled field,
a read-only value and an invalid field.

```html
<RSearchBox label="Find saved name" placeholder="Find saved name" v-model="query"/>
```

Escape clears a nonempty editable search field. The clear button returns
focus to the field and updates its model. It is outside the Tab sequence.
[Events.rv](../examples/search/src/Events.rv) listens on the parent for
native input (I), change (C) and the browser-specific search event (S).
Clicking clear can commit an edit on blur. The component does not
synthesize a second input event for that click. Use the bound model when
you need the latest value after either form of clearing.

## Avatar groups

Use `RAvatarGroup` with an accessible name and one `RAvatarGroupItem` per person.
The group supplies the avatar size (32 by default). Omit `layout` for spread
spacing or set it to `stack` for overlapping circles.

```html
<RAvatarGroup aria-label="Reviewers" layout="stack" :size="32">
  <RAvatarGroupItem name="Mary Jackson"/>
  <RAvatarGroupItem name="Dorothy Vaughan"/>
</RAvatarGroup>
```

Set `dir="rtl"` on `RFluentProvider` to switch spacing and generated initials
together. Local HTML direction alone changes flow and leaves the provider
context unchanged. Use lowercase `ltr` or `rtl`, or omit the attribute to inherit.
See [Direction.rv](../examples/avatar-groups/src/Direction.rv) for runtime changes.
Pie layout and automatic overflow are outside this example.

Use `partition_avatar_group_items(&people, AvatarGroupLayout::Stack, None)`
to split a slice before rendering. With six people and the default limit
of five, the first two go into overflow and the last four remain inline.
Both slices borrow the original data. Pie partitioning returns at most
three inline items and the whole nonempty slice for overflow. The helper
does not render a pie. Use a limit of at least two for normal truncation.

### Avatar group overflow

Place `RAvatarGroupPopover` after the inline members. Supply the number of
hidden people explicitly and wrap each member in a native list item.
The popover provides 24 px avatars and shows each name once to assistive
technology. The trigger shows an icon below 24 px and caps counts at 99+.

```html
<RAvatarGroup aria-label="Reviewers" layout="stack">
  <RAvatarGroupItem name="Mary Jackson"/>
  <RAvatarGroupPopover :count="2">
    <li><RAvatarGroupItem name="Ada Lovelace"/></li>
    <li><RAvatarGroupItem name="Grace Hopper"/></li>
  </RAvatarGroupPopover>
</RAvatarGroup>
```

Use `:default-open="true"` for an initially expanded list. For controlled
use, bind `:open` and handle `@open-change`. The parent can decline a
request by keeping its current value. See [Controlled.rv](../examples/avatar-groups/src/Controlled.rv).

### Star ratings

Use `RRatingDisplay` for a read-only score. Stars round to the nearest
half while the adjacent number keeps the supplied value. Compact mode
uses one filled star. Counts use en-US digit grouping. Override the
generated accessible name with `aria-label` when the score needs context.

```html
<RRatingDisplay :value="4.5" :count="1234" color="marigold"/>
<RRating aria-label="Service" name="service" :step="0.5"
  :value="score" @update:value="propose"/>
```

`RRating` uses native radio inputs. Each item has one stop for whole
stars or two options for a half step. Tab enters the group and arrow
keys change the selection. Give each group a distinct name or let
the component generate one. Use `:default-value` for local state.
With a controlled value, `@update:value` receives an `f64` request.
A parent can decline it without moving keyboard focus back.
See [Interactive.rv](../examples/ratings/src/Interactive.rv).
For half steps, set the direction on `RFluentProvider`. In RTL the
right half selects the lower value. A local `dir` can reorder the stars
without swapping the two radio targets inside a star.
Try [Direction.rv](../examples/ratings/src/Direction.rv) to compare both.
The static and interactive examples use the standard star icons.
Custom glyphs and language-dependent formatters are not covered.

### Lists and standalone options

Use [RList](../examples/lists/src/App.rv) with RListItem for a native
unordered list. Set `navigation-mode="items"` to move focus among rows
with Up, Down, Home and End. Listen for `@action` on a row. For selection
use `selection-mode="single"` or `"multiselect"`. Supply distinct,
document-unique item values because they also identify the rows.
`disabled-selection` leaves the row navigable. A request sends a
`Vec<String>` through `@selection-change` and `@update:selected-items`.
Use `:default-selected-items` for local state or `:selected-items` for
[controlled selection](../examples/lists/src/Controlled.rv).

Use [RListbox](../examples/listboxes/src/App.rv) to keep focus on the
container while its active descendant changes. Give each ROption an
explicit unique value without whitespace. ROptionGroup accepts a label.
Use `multiselect` for checkable options. `@option-select` receives the
option value and the proposed `Vec<String>`. Bind `:selected-options`
to control acceptance or `:default-selected-options` to initialize it.
See the [fixed owner example](../examples/listboxes/src/Controlled.rv).
In multiple selection, RListbox and RCombobox append a newly selected key
and remove a toggled key without reordering the remaining keys.

The [palette example](../examples/listboxes/src/Palette.rv) sets theme tokens on
a container and switches an inner provider independently. Use
`--colorCompoundBrandBackground` for a checked box, `--colorNeutralForegroundInverted`
for its mark and `--colorStrokeFocus2` for the keyboard outline. Setting only
`--colorBrandBackground` leaves the compound color unchanged. Option text inherits
the provider's alignment, even when a list uses a different local direction.

In the [grouped example](../examples/listboxes/src/Direction.rv), press
Reverse to switch the provider direction. It sets the alignment of group
titles and option captions, including wrapped captions. Local direction
sets the order of the check mark and caption. A group has a separator when
another group or an option follows it. The last group has no trailing line.
These measurements cover short vertical lists and plain text. Nested
navigation, range selection, automatic scrolling to an offscreen active
option, rich custom indicators and virtualized lists remain unmeasured.

## Dropdown

Use [RDropdown](../examples/dropdowns/src/App.rv) with a required
`aria-label` and plain ROption children. Give each option a unique
nonempty value without spaces. The button retains focus while the
listbox is open. Arrow keys move the active option. Enter or Space
selects it. Escape dismisses the list. Disabled options can be active
but cannot be selected.

For a [controlled owner](../examples/dropdowns/src/Controlled.rv), bind
both `:selected-options` and `:value` (display text). Use their default
counterparts for initial state. Handle `@option-select` with the option
value and proposed vector. In the measured sequence keyboard selection
closes before the request, pointer selection closes afterwards.
See the [size and appearance matrix](../examples/dropdowns/src/Styles.rv).

To [derive the caption from the selected option](../examples/dropdowns/src/Selection.rv),
omit `value`. Changing the selected key reads the matching label while the
list is open or the button has focus. Increment `:selection-revision` on
accepted replacements that might repeat the same key. Leave it unchanged
when rejecting a request. Use `default-value` for the initial caption.
Replacing the selection after the list closes and loses focus shows the
placeholder because the options have unmounted. Bind `value` to take
precedence over the derived label when options change or disappear.

The default minimum width is 250px. In a [narrow settings column](../examples/dropdowns/src/Narrow.rv),
set the root's minimum width to zero and its width to the column width.
For example, pair `<RDropdown class="fit" aria-label="Language">` inside
`<div class="cell">` with these scoped rules.

```css
.cell { width: 108px; }
.cell > .fit { min-width: 0; width: 100%; }
```

Only the caption shrinks. It displays an ellipsis while the expand icon
retains its size. Pass the full display text to `value` for accessibility.
The 250px listbox has independent positioning. Avoid clipping the entire
field or styling private option and caption classes.

Multiselect, filtering, typeahead, clear buttons, controlled opening,
custom rendering and scrolling long lists remain open.

## Editable Combobox

Use [RCombobox](../examples/comboboxes/src/App.rv) for an editable single choice
by default. Supply an accessible label and unique ROption values
without spaces. Listen to the native `@input` for edits. `@open-change`
reports visibility and `@option-select` proposes a value and selection.
Text entry activates the first matching label prefix. The full list
remains visible. Arrow keys move through options, including disabled
ones. Enter accepts an enabled option. Tab reaches the separate expand
button. Shift+Tab returns to the editor and selects its contents.
Enter also opens a closed list. After moving with the arrow keys,
Space accepts an enabled option. Tab accepts a complete match before
moving to the expand button. The example uses `@input.capture` to observe
the edited text before any selection reset. Clearing the text requests
an empty selection. Escape discards the draft by default.

The [freeform example](../examples/comboboxes/src/Freeform.rv) sets `freeform`
on the combobox. Unmatched input survives Escape, dismissal with the expand
button and focus leaving the control. Listen to `@input` to read that text.
Retaining text creates no new option. When reopening with the pointer, the
current selection and `disable-auto-focus` determine the active option.
Type `d`, press Escape and click the expand button. With automatic focus
off, no option is active. With it on, Amber becomes active. The editor
still shows `d` in both cases.

Open Gallery through Tabs, Lists and options, then Color choices.
Select Work under Category, Tab into Label color, type d and press Enter.
The example reports Denim label for Work. The measured Combobox uses
ASCII text and a single column. Controlled freeform entry, filtering,
localization of the expand label and long lists remain outside this check.

While a single selection is being edited, the option list can change. On
dismissal the editor resolves the committed key against the current options.
Renaming an option outside an edit leaves the existing caption unchanged.
To check both cases, run `node tools/reference/combobox_selection_changes.cjs`
from the repository root, then
`python -B tools/combobox_selection_changes.py $cli $renderer $reference`.
The 44 cases share a single host. For archived batches, pass
`combobox_selection_changes`, `comboboxes` or `combobox_multiple` as the suite
in a `visual_recheck.py` manifest. Supply the first reference directory
of each host. The image pairs identify the remaining scenarios.

### Multiple selection and controlled updates

[Multiple.rv](../examples/comboboxes/src/Multiple.rv) sets `multiselect`.
The editor holds the search text and the rows show the selected options.
Picking an enabled option clears the draft and leaves the list open.
Tab moves focus without selecting the active option. Use
`:default-selected-options` to seed local state or `:selected-options` to
control the keys. The component requests a model update and sends
`@option-select` with the toggled key and the proposed `Vec<String>`.
The parent decides which keys to keep. Use native `@input` to observe edits.

In Gallery, choose Buttons → More actions → Choose recipients. On the
Report recipients page, try selecting Ada, Ben and Drew. Coral is disabled.

[ControlledEdge.rv](../examples/comboboxes/src/ControlledEdge.rv) also binds
`:selection-revision="selection_revision"`. Change this optional `i32` when
the parent accepts a replacement selection that can contain the same keys.
Keep it stable on rejection and unrelated renders. Equal Rust vectors alone
cannot signal replacement. When returning to single selection the component
resolves the first matching label in document order. A bound `:value` or a
pending draft takes precedence. The separate `options-revision` tracks
replacement of the available options for automatic activation.

Run `node combobox_multiple.cjs` in `tools/reference`. From the repository
root run `python -B tools/combobox_multiple.py $cli $renderer $reference`
with the resulting reference directory. Append `--recheck <capture>` to
rescore saved evidence. See [the measured cases](parity.md#editable-multiple-selection).

### Navigating changing options

[Navigation.rv](../examples/comboboxes/src/Navigation.rv) uses a stable key for each option.
Set `disable-auto-focus` to skip automatic activation of the first option when no selection exists.
With the list open and no active option, either arrow key (Up or Down) activates the first row.
Page Up and Page Down move up to ten rows from an active option, stopping at the list boundary.
When there is no active option, these page keys leave it unset.

Use `:input-tab-index="editor"` and `:expand-icon-tab-index="icon"` on RCombobox
to change the input and expand button independently. RDropdown forwards
`:button-tab-index="editor"` to its trigger. Use 0 for sequential focus or -1 to
skip a control while keeping it available for explicit focus. Disabled controls
stay outside the sequence. See [Tabs.rv](../examples/comboboxes/src/Tabs.rv).
Run `node tools/reference/picker_tabs.cjs`, then
`python tools/picker_tabs.py <cli> <renderer> <reference>` from the repository root.
Append `--recheck <capture>` to reuse the recorded four variants.

Before changing a shared style, run
`python -B tools/style_consumers.py crates/rufluent/src/combobox.css crates/rufluent/src/ROption.rv crates/rufluent/src/RListbox.rv`
from the workspace root. The report lists direct style users, downstream library
components and matching source files by consumer package. Prepare each listed
package and exercise the affected views, including alternate entries. For example,
TagPicker uses its own option template with the shared combobox focus style.
The scan follows explicit component tags, Rust imports and external style links.
Check runtime slot composition, dynamically chosen views and deep selectors separately.

The four theme and scale variants of each picker example run in one host.
Run `python -B tools/comboboxes.py <cli> <renderer> <reference>` for the basic
case or add `--editing` or `--freeform` for the corresponding reference.
From `tools/reference`, run `node comboboxes.cjs` with the same three variants.
Save the output directories as `$defaultRef`, `$editingRef` and `$freeformRef`.
Run the group from the repository root.

```powershell
python -B tools/comboboxes.py $cli $renderer $defaultRef --include editing $editingRef --include freeform $freeformRef
```

The default and editing scenarios share one App.rv host. Freeform.rv runs
in a second host. The command prints the two directories in first-use order.
To review those records offline, append `--recheck $appRun --recheck $freeformRun`.
For three older, separately saved runs, append
`--recheck $defaultRun --recheck $editingRun --recheck $freeformRun`.
Both forms reuse the saved screenshots and action traces.

Use `python tools/dropdowns.py
<cli> <renderer> <reference>` with no mode flag, `--controlled`, or `--styles`.
Match the reference directory to the mode. Each command prints a capture
directory. Append `--recheck <capture>` to the same command to score those
images and events again without launching the host. Keep the original files
and paths. Older runs without capture.json need one fresh capture.
The new output directory contains report.json and pairs.json. Each pair
points to one frame and lists its visible DOM rectangles. The report counts
zero-area rectangles separately in emptyRegions.
Pass multiple manifests to `python tools/gallery_pixels.py --pairs <first/pairs.json> <second/pairs.json>`
to review different modes together. Use the manifests from the new output directories.
The renderer argument identifies a path, not a source revision. Save its revision separately.

When a parent replaces an option collection but reuses the same keyed rows, bind
`:options-revision="revision"` on `RCombobox` and change the parent’s `i32` revision
on replacement. Keep it stable for unrelated renders. An open combobox without an
active option then checks for a first option if automatic focus is enabled.
Static lists can omit this prop. See `examples/comboboxes/src/Revision.rv`.

Run `node combobox_revision.cjs` in `tools/reference`. Use its output directory as
`$reference` and run `python -B tools/combobox_revision.py $cli $renderer $reference`
from the workspace root. Append `--recheck <previous-output-directory>` to reuse the trace.

Run `node combobox_navigation.cjs` in `tools/reference`, then run
`python -B tools/combobox_navigation.py $cli $renderer $reference` from the project root
using the printed directory. This keyboard test distinguishes a missing
`aria-activedescendant` from an ID that no longer resolves after removal.
The report counts these differences even when neither side has a visible active option.
Append `--recheck <original-output-directory>` to verify the saved matrix and rescore
its trace without launching the host. The report counts missing native references
paired with unresolved browser IDs in `absentVsUnresolved`. These still fail the
strict comparison. Older captures without hashes are checked against their saved
scenarios, decoded states and issues.

### Comparing replacement and selection

[Replacement.rv](../examples/comboboxes/src/Replacement.rv) compares a
local editor with three parent responses. Accept stores the proposed text,
Reject keeps the previous value and Rewrite supplies Denim. Compare the
history of selection requests with the input and change events reaching the
surrounding element. Options lists the mounted DOM nodes and their
`aria-selected` attributes, including options hidden from the accessibility
tree. Preedit shows the last sampled composition range in UTF-16 units.

From `tools/reference`, run `node combobox_replacement.cjs`. Use
`node combobox_replacement.cjs --stable-children` for a separate recording
that reuses the options array. Return to the workspace root and run
`python -B tools/combobox_replacement.py $cli $renderer $reference`
for each directory printed by the recorder. The two recordings can disagree
after a prefix miss. Keep their reports separate. The replay compares the
component and container logs. Browser document events are extra diagnostics.

With the workspace renderer, set `$renderer` to `git`. Add `--case cursor`
to check the active option during left and right arrow navigation across
all four profiles. Omit the filter for all 37 sequences. To score a capture
offline, repeat its arguments and add `--recheck <capture-directory>`.
The scene's `hasPopup` flag marks an explicit menu. An editable combobox
without that flag still exposes a listbox popup to AccessKit.

[Activation.rv](../examples/comboboxes/src/Activation.rv) separates
press and release on the input and its expand button. Test a drag
outside before releasing, a return to the button, and individual Enter,
Space and Escape edges. In this example Ctrl+J and Ctrl+K call the DOM
click method on the expand button and input, respectively.

Run `node combobox_activation.cjs` in `tools/reference`. The recorder
keeps all attempts. If a profile fails the five-frame check, use
`node combobox_activation.cjs --retry $reference` to re-record that
whole profile in a new directory. With a complete recording, run
`node combobox_activation.cjs --verify $reference`, then return to
the repository root and run
`python -B tools/combobox_activation.py $cli $renderer $reference`.
Use the absolute path of the new directory for `$reference`.
The replay checks the component history, focus, selection, accessible
options, geometry and screenshots at each step. Document event traces
are available for diagnosis. The shortcut keys belong to this fixture.

For a state-by-state comparison of typing, pointer activation and IME use
[Interleave.rv](../examples/comboboxes/src/Interleave.rv) and
[InterleaveDisabled.rv](../examples/comboboxes/src/InterleaveDisabled.rv).
For ten additional preedit, blur, field click and Escape paths, run
`node combobox_interleave.cjs --composition` from `tools/reference`.
From the workspace root, use the printed directory as `$reference` with
`python -B tools/combobox_interleave.py --composition $cli $renderer $reference`.
Pass `--composition` for planning and trace replay too. Each mode checks
its own sequence hash and rejects the other mode's data.

Run `node combobox_interleave.cjs` in `tools/reference` and save the
printed directory as `$reference`. From the workspace root, run
`python -B tools/combobox_interleave.py --plan-only $reference` to verify
the recorded jobs. Replace `--plan-only` with `$cli $renderer` to run
the four profiles. To rescore the same captured jobs, use
`--trace $previous` in place of `$cli $renderer`.

To isolate how React option identity affects the active descendant, run
`node combobox_interleave.cjs --stable-children` in `tools/reference` and save
the printed folder as `$stable`. From the workspace root, run
`python -B tools/combobox_interleave.py --trace $previous --stable-reference $stable $reference`.
Add `--composition` to both commands for the composition suite. The original
trace must include its capture hashes. Both recordings must use the same
actions, browser and option markup. The tool scores one native trace twice,
keeps the original `report.json`, and writes a separate `stable/report.json`.
Either set of differences yields a nonzero exit code.

To check whether the first frame observer reads the options too early, use the default and composition reference folders together.

```text
python -B tools/combobox_timing.py <cli> <ruvis> <general-reference> <composition-reference>
```

For a targeted run, append `--case general/held-editor` or repeat `--case` with other exact `general/NAME` or `compose/NAME` keys from the corresponding steps files. Each selected scenario still runs in all four profiles. Supply the same selection when checking the saved trace.

The tool adds a second DOM read to an isolated copy of the editable fixture. It runs 164 paths in one host, including both themes and scales. The disabled entry remains in the full interleave suite. The second read uses a 1 ms timer within the existing 32 ms wait. It reads mounted options and the raw active descendant independently of visible accessibility nodes. The report keeps the original checks and lists differences at the first read, second read or both under `timing`. The second read cannot erase an earlier failure. Append `--recheck <run-directory>` to rescore the saved matrix without a build.

The Interleave example changes `options-revision` when the parent logs input, an open state change or a selection. React recreates the option elements on these updates. The timing tool keeps this binding with `--rebuild-options` and removes it in its default static copy. Pass the original mode to `--recheck` since each source has a distinct hash.

Append `--stable-references <stable-general> <stable-composition>` to also compare the same trace with both stable-children recordings. The tool verifies the React sources and action sequences and writes the extra scores to `stable.json`. Compare the default copy with `stable.json` and the rebuilding copy with `report.json`. A difference in either comparison still gives a nonzero exit code. Check marks and focus rings are descendants of an option. The list observer compares the ordered option nodes so a decoration change alone cannot restore first-option focus.

To test two disable/restore cycles, run `node combobox_toggle.cjs` in
`tools/reference`. Use its own printed folder as `$toggle`. After preparing
the component library and combobox example, run
`python -B tools/combobox_toggle.py $cli $renderer $toggle` from the root.
Ctrl+G toggles the disabled state and Ctrl+J clicks the arrow by script.
Check the same button survives both cycles, focus skips it while disabled
and both directions of Tab reach it again. A captured click while disabled
must leave the popup closed. Native Tab traversal is measured through focus.

The 33 sequences distinguish key presses, direct insertion, preedit and
commit, and pointer activation versus a DOM click. Check the first
frame read and final tree separately. An unavailable DOM field, a missing
click and a different `isTrusted` flag have distinct report entries.
Use a CLI with both active descendant fields for the final DOM check.
These sequences have no pixel comparison.

## SwatchPicker

Use [RSwatchPicker](../examples/swatches/src/App.rv) with RColorSwatch
buttons. Give the group and each button an accessible label. Set a
unique value and a CSS color per button. The default square is 28px.
Use `extra-small`, `small`, `medium` or `large` and `rounded` or
`circular` for other [sizes and shapes](../examples/swatches/src/Sizes.rv).
Small spacing is 2px and the default gap is 4px.

Arrow keys move focus without committing. Space and Enter select.
The `@selection-change` listener receives the requested value and
color string. Set `default-selected-value` for initial state, or bind
`selected-value` to keep the owner in control. For a
[grid](../examples/swatches/src/Grid.rv), set `layout="grid"` and
wrap each row in RSwatchPickerRow. Home and End stay on that row.

Use `focus-mode="tab"` to visit each enabled swatch with Tab or Shift+Tab. The picker leaves the arrow keys, Home and End to the browser. In the [Tab example](../examples/swatches/src/Tab.rv), choose Switch mode to return to the default arrow navigation.

```powershell
Push-Location tools/reference
try {
    $capture = node swatch_tab.cjs
    if ($LASTEXITCODE) { throw 'Chrome' }
    $web = (Resolve-Path $capture[0]).Path
} finally { Pop-Location }
python -B tools/swatch_tab.py $cli $renderer $web
```

In Gallery, follow Tabs → Lists and options → Color choices.
The accent picker reports the selected name and CSS color or image source.
Choose Bands, use Add gold, then choose the new Gold button. Open
Related examples and use Back to routing to return to the lists.

The [pattern picker](../examples/swatches/src/Media.rv) uses RImageSwatch
with `src="./bands.svg"` and `value="Bands"`. Its selection payload contains
the value and image source. The background fills the button using
`cover` without repetition. REmptySwatch keeps its dashed border and
fires a native click without changing the selection. Supply a label for
each button. Use an image packaged with the example.

The [themed picker](../examples/swatches/src/Brand.rv) sets CSS variables
on one RSwatchPicker. `--colorBrandStroke1` colors the selection and
unselected hover rings. A selected swatch uses
`--colorCompoundBrandStrokeHover` on hover. Pressing uses
`--colorCompoundBrandStrokePressed`. The keyboard ring uses
`--colorStrokeFocus2` with a `--colorStrokeFocus1` gap. The disabled
icon inherits `--colorNeutralForegroundInverted` and rounded corners
use `--borderRadiusMedium`. The color and image values stay unchanged.

Coverage here is for enabled row navigation with disabled options and
a rectangular controlled grid. Uneven rows, runtime removal of the
remembered item, forced colors, custom icons and border color overrides
are not part of the acceptance set.

## Keyboard entry for inline menus

A [standalone menu list](../examples/menus/src/ContentColumn.rv) remembers
the focused command or link. Tab and Shift+Tab move between lists.
On returning, focus resumes at the last visited item. Removing or hiding
that item lets the next Tab enter from the corresponding edge. A menu in
an `RMenu` popover keeps its trigger and focus restoration behavior.

## Menu item titles

In [the menu title example](../examples/menus/src/ContentColumn.rv),
`#content` supplies a title for a command, link, checkbox, radio item or
switch. It takes precedence over the default slot. With neither title,
`#subText` is omitted. Give an icon-only item an `aria-label`. A shortcut
in `#secondaryContent` remains visible independently of the title.
In [BidiShortcuts.rv](../examples/menus/src/BidiShortcuts.rv), each
shortcut wraps within its own column. Local direction controls which
side the column occupies. The provider aligns the text inside it.

## Menu links

Use [RMenuItemLink](../examples/menus/src/Links.rv) in RMenuList for
a destination. Set `href` on the anchor and keep the menu's arrow
navigation. Enter activates the link. Space activates it on release.
Disabled items remain reachable with arrows but cannot be activated.
The example calls `prevent_default()` on Rename to cancel navigation.
The menu still closes. The Gallery handles its routing locally.
The native host exposes the destination. External browser navigation
is outside the tested contract.

## Data grid

Use [RDataGrid](../examples/datagrids/src/App.rv) for a grid of text
cells with keyboard navigation. Set an accessible name on the grid.
Group RDataGridRow children in RDataGridHeader and RDataGridBody.
Use RDataGridHeaderCell in the header and RDataGridCell in the body.
The row groups keep separate roles and share a single sequence of row
indices. Text cells accept focus. Selection controls receive focus directly.

For a [sortable grid](../examples/datagrids/src/SortFiles.rv), set
`sortable` on RDataGrid. Give each sortable header a `column` key or
wrap it in an RColumnIdContextProvider with the same `value`. An
explicit key wins. Omit the key and provider or set `:sortable="false"`
to leave a header static. The header owns `aria-sort`. The native
button inside it receives focus. Enter, Space and pointer activation
request ascending order for a new column, then alternate directions.

Use `default-sort-column` and `default-sort-direction` for an
[initial sort](../examples/datagrids/src/SortInitial.rv).
Supplying either `sort-column` or `sort-direction` controls the pair.
A parent can [accept the updates](../examples/datagrids/src/SortAccepted.rv)
through `@update:sort-column` and `@update:sort-direction`, or
[keep a fixed order](../examples/datagrids/src/SortLocked.rv).
The separate `@sort-change` notification carries two Rust strings,
the column key and `ascending` or `descending`. The grid manages the
header indicator. The parent sorts its records, renders the rows with
stable keys, and passes matching ordered IDs to `:items` for selection.
When rejecting a request, keep both the rows and the controlled values
unchanged. Use `#sortIcon` to replace the active indicator.

For [multiple selection](../examples/datagrids/src/Multiple.rv), set
`selection-mode="multiselect"` and pass the ordered row IDs to `:items`.
Give each body row a matching unique ID. An explicit `row-id` takes precedence.
If omitted, the row reads `value` from the nearest `RTableRowIdContextProvider`.
Header rows ignore the provider. Put RDataGridSelectionCell
first in every row, including the header. Give each control a distinct
`indicator-label`. Space on a body cell or a click on its row toggles
selection. The header checkbox selects or clears all rows.
For [single selection](../examples/datagrids/src/Single.rv), use
`selection-mode="single"`. The header keeps the empty first cell.

Use `default-selected-items` for initial state. To [control selection](../examples/datagrids/src/Controlled.rv),
bind `:selected-items` and handle `@selection-change`. Each request
contains the proposed IDs as a Rust `Vec<String>`. Keep the bound IDs
unchanged to reject a request. After a rejected click on the mixed
header, the indicator still shows a dash while the native checkbox
reports unchecked until the mixed state changes, as in Fluent v9.

Tab enters the grid and leaves from the remembered cell. Arrow keys
stop at the edges. Home and End stay in the row unless Control is held.
Set width in consumer CSS to fill a panel. The default body cell has a
44px minimum height. Use [small](../examples/datagrids/src/Small.rv)
for 34px or [extra-small](../examples/datagrids/src/ExtraSmall.rv)
for 24px. The latter removes the row divider.

In the Gallery delivery schedule, choose a row and press Enter on
Team to sort. The selection follows that record. The tests cover
rectangular text grids in cell focus mode. Column resizing, editable
contents, focus after removing the active cell and virtual rows remain
untested. For an HTML table see [RTable](../examples/tables/src/Sort.rv).

## Navigation

[Hover.rv](../examples/nav/src/Hover.rv) pairs medium LTR buttons with
small RTL links. Move from Calendar to Home, then Apps and Settings.
The previous row fades out as the new row fades in. Both backgrounds
use the same 100 ms linear transition under either motion preference.
The selection marker stays on Home. See [the timed comparison](parity.md#navigation-row-hover-timing).

Wrap RNav in a named HTML nav as in [the consumer](../examples/nav/src/App.rv).
Give every item and category a unique string value. RNavItem renders a
button or, with a nonempty href, a link. It forwards the click before
selection. Cancel the click to decline navigation. Tab follows visible
items in document order. Enter and Space activate the focused item.
The example uses a local fragment and does not test external navigation.

[Categories](../examples/nav/src/Categories.rv) pairs RNavCategoryItem
with RNavSubItemGroup inside RNavCategory. Set multiple to false to keep
one section open. A collapsed section marks the current subpage on its
header. Use default-selected-value and default-open-categories for local
state. Bind selected-value, selected-category-value and open-categories
to control them independently. [Locked](../examples/nav/src/Locked.rv)
logs nav-item-select and nav-category-item-toggle requests but keeps
the supplied state. Use the corresponding update events to accept edits.

In [CategoryMotion.rv](../examples/nav/src/CategoryMotion.rv), press Tab
and Enter to expand Files, then Enter again to close it. Tab moves to
Projects after Files closes. The arrow turns in 150 ms. Place RNavSubItem
rows directly in the default slot of RNavSubItemGroup. The group measures
from the top of the first row to the bottom of the last row. Extra content
above or below the rows falls outside that measurement. The height limit
and opacity change over 200 ms.
The limit is released after expansion so the open group can grow.
Closing makes items inert immediately and removes them after the fade.
Reduced motion shortens both transitions to 1 ms.

For an [inline navigation drawer](../examples/nav/src/Drawer.rv) supply
aria-label and bind open. Put items in RNavDrawerBody. Up and Down cycle
through enabled items. Home and End move to the first and last. Once a
body item has focus, Tab moves to the footer and reverse Tab returns to
the last focused item. [Tabbable](../examples/nav/src/Tabbable.rv) keeps
every enabled item in sequence. The example uses a permanently open,
default-width inline drawer. The [direction example](../examples/nav/src/DrawerDirection.rv)
compares the 260px default with an explicit `size="small"` drawer at 320px.
Use `position="end"` to place the separator on the opposite edge. In a
flex column, use `RNavDivider` for a non-growing divider next to a flexible spacer.
Overlay navigation and focus recovery after
removing a focused item are not covered by these checks.

### Application entries and notifications

[Application entries](../examples/nav/src/Apps.rv) use RAppItem for a
button or local link and RAppItemStatic for a noninteractive title.
Give RHamburger a descriptive aria-label. In a [split item](../examples/nav/src/Split.rv),
the main button selects a page. Set `action-label` for a command and
`toggle-label` for a [toggle button](../examples/nav/src/SplitToggle.rv).
Both accept descriptive labels and reveal their icons on hover or focus.
Replace the defaults with `#actionIcon` and `#toggleIcon`.
The [density and direction example](../examples/nav/src/SplitMotion.rv)
shows the 46 px leading inset inside a category. The secondary buttons
stay 28 px wide and follow the reading direction. Small density reduces
their top padding from 9 px to 5 px. The icons fade over 150 ms or
0.01 ms with reduced motion. The row background changes over 100 ms.
The `@action-click` and `@toggle-click` handlers receive the original
pointer event. Cancelling the toggle click prevents the checked update.

Use `v-model:checked` for controlled state or `:default-checked="true"`
for an initially pressed local toggle. [The two-slot example](../examples/nav/src/SplitLife.rv)
uses Tab to move from the main item to the command and then the toggle.
Setting the toggle label to `None` removes that button. Restoring the label
creates a new toggle with the current default. Changing the default while
mounted preserves the user's choice. The menu slot remains unsupported.

[Standalone Toast](../examples/toast/src/App.rv) lays out the media,
title, action, body, subtitle and footer in a shared grid. Place media
and action templates on RToast, and the subtitle on RToastBody.
Standalone notices stay visible until the consumer removes them.
Open **Navigation → Open workspace tools** in the Gallery, focus
Budget and press Tab then Space to pin it. Undo pin removes the notice.

[Inline notifications](../examples/toast/src/Live.rv) use RToaster
inside a positioned container. Give each direct li a stable document ID,
tabindex 0 and references to its title and body. Pass visible IDs in
order through items and urgent IDs through assertive-items. Handle
dismiss(id) and dismiss-all by removing the corresponding items. Wrap
an action in RToastTrigger to request dismissal after an uncancelled click.
Delete requests removal of one item. Escape requests removal of all.

Use one `RToaster` per stack. Set `position` to `top-start`, `top`,
`top-end`, `bottom-start`, `bottom` or `bottom-end` (default). The
provider direction determines the start and end edges. A local `dir`
controls the content. The centered positions stay in the middle.
In [Placement.rv](../examples/toast/src/Placement.rv), press Next to show
all six stacks and cycle through the four direction combinations.
Keep items in visual order. To place new notices nearest the chosen edge,
prepend them to a top stack and append them to a bottom stack.

In Gallery choose Tabs → Lists and options → Navigation → Open workspace
tools → Refresh calendar. Tab twice and press Enter to dismiss the update.

The default timeout is 3000 ms. [Timed](../examples/toast/src/Timed.rv)
sets the group timeout and [Durations](../examples/toast/src/Durations.rv)
overrides it for one item. A negative timeout keeps an item visible.
Hover or focus within an item pauses its CSS animation. Give new notices
new IDs. The queue reads newly added IDs after layout and suppresses
announcements while focus is inside the group. This version supports
inline bottom-end placement in LTR. It does not observe edits under a
retained ID, pause on window blur or implement the portal controller.

### Trees

Use [a nested tree](../examples/tree/src/App.rv) for a fixed hierarchy.
Give every RTreeItem a distinct value, put RTreeItemLayout first and
add a child RTree only on branches. Use item-type="branch" for these
parents. Pass default-open-items to initialize the set, or open-items
to own it. A controlled parent can reject an open-change request.
[People](../examples/tree/src/Persona.rv) use RTreeItemPersonaLayout
with a media slot and an optional description.

In [Tree direction](../examples/tree/src/Direction.rv), press Reverse to
switch the surrounding provider between LTR and RTL. The first column
inherits direction. The small tree keeps LTR and the last tree keeps RTL.
The provider sets the indentation side, collapsed chevron direction,
persona padding, text alignment and order of generated avatar initials.
Explicit initials keep the supplied order. The local direction orders the
avatar and text. Expanded chevrons point down in both directions.

Tab enters at the last focused item. Up and Down follow visible items.
Right opens a branch or enters the first child in left-to-right mode.
Left collapses it or returns to its parent. Those directions reverse
for RTL. Home and End jump to the first and last visible items.
Single ASCII letters and digits search forward and wrap.

Use checked-items with selection-mode="single" or "multiselect".
Space activates the native selector while keeping focus on the item.
The parent receives checked-change(value, checked) and the full list
of checked values via update:checked-items. Compare [accepting](../examples/tree/src/Multiple.rv)
and [rejecting](../examples/tree/src/Locked.rv) the same requests.
This API covers boolean choices. Mixed states and cascading selection
are outside this example.

For a [flat tree](../examples/tree/src/Flat.rv), render visible items
as siblings, in traversal order. Supply parent-value on non-root rows.
Provide one-based aria-level, aria-posinset and the sibling count
aria-setsize. Pass open-items to RFlatTree and handle open-change
to update the set and visible rows together.

In Gallery choose Tabs → Lists and options → Navigation → Open workspace
tree. Open Team folder, move to Meeting notes and return with Left.
Collapse Team folder, then Tab to Offline folder and expand it. From Tickets,
Tab enters the flat Project index. Right twice opens Design files and moves
to Color palette. Down moves to Font samples. Left twice returns to the
parent and collapses it. The bookmarks stay open even though Project index
and Workspace files share the same branch value. Tab out from Release notes
and press Shift+Tab to check that focus returns to that leaf.

## Color controls

Start with the [color slider example](../examples/color-sliders/src/App.rv).
Wrap the controls in `RFluentProvider`. Bind hue in degrees (0 through
360), saturation and value in fractions (0 through 1). Alpha is also a
fraction and defaults to 1. `rufluent::hsv_rgb` returns opaque CSS hex.

```html
<RColorPicker :hue="hue" :saturation="sat" :value="brightness"
              @color-change="update">
  <RColorSlider aria-label="Hue"/>
  <RColorSlider channel="saturation" aria-label="Saturation"/>
  <RColorSlider channel="value" aria-label="Brightness"/>
</RColorPicker>
```

The picker listens to bubbling range input events and emits
`color-change(channel: String, value: f64)`. Update the corresponding
field to accept a request. [Keeping the bound value](../examples/color-sliders/src/Locked.rv)
rejects it. The native `input` and `change` events remain separate.

* [Standalone sliders](../examples/color-sliders/src/Standalone.rv) accept
  `default-hue`, `default-saturation` and `default-value` for local state.
  Their `color-change` event carries three numbers (hue, saturation, value).
* [Vertical sliders](../examples/color-sliders/src/Vertical.rv) use
  `vertical` on each slider and `row` on the picker. Use `shape="square"`
  to remove rail rounding.
* [RAlphaSlider](../examples/color-sliders/src/Alpha.rv) edits opacity.
  With `transparency`, increasing the input decreases opacity. Its
  `alpha-change` emits opacity in both modes. The example uses the offline
  gradient without the external checkerboard.
* [RColorArea](../examples/color-sliders/src/Area.rv) reads the picker
  color. Bind `@color-change` directly to the area to receive all three
  HSV values together. Label both range inputs using `saturation-label`
  and `value-label`. Left and Right adjust saturation, Up and Down
  adjust brightness. The next Tab stop follows the last axis used.
  Drag outside the surface to reach a limit. The [controlled example](../examples/color-sliders/src/AreaLocked.rv)
  keeps the original color.

In Gallery open Tabs → Lists and options → Color choices → Mix a color.
Adjust the four channels, move into the two-axis area and use Reset color.

### Nested tree roots

Place [RTreeRootReset](../examples/tree/src/Reset.rv) around an inner RTree
to give it its own accessible name, size, open items and selection state.
The inner tree starts at level 1. Use distinct values within each root.
[The same value can occur in both roots](../examples/tree/src/Shared.rv).
The reset coordinates a single sequential Tab stop across the two trees.

Events still bubble. In [the multiple selection example](../examples/tree/src/Both.rv)
selecting Private first collapses Shared, then notifies the inner and outer
selection handlers. The inner root stays visible. Bind and update each
checked list independently. Use the reset-keys.json and reset-pointer.json
scenarios with Both.rv to replay the keyboard and pointer paths.

### Resizing a table column

Place `RTableResizeHandle` in the header cell's `#aside` slot. Give both
components the same integer `:width` in CSS pixels. Apply bounds in
`@resize` and write back the new width. To start keyboard editing, set
`:active` from a named button. Left and Right move 20 px or 5 px with
Shift. On `@finish`, clear the flag and restore focus to that button.
Enter, Space and Escape all keep the latest width. The idle separator
stays out of the Tab order while its 16 px pointer target remains active.

See `examples/tables/src/Resize.rv` and `examples/tables/resize.json`.
That example uses `user-select: none` on its table to keep a drag from
selecting adjacent text. In Gallery, open Notifications and choose
Resize owner in File commands. Only left-to-right resizing is covered.

The **File view** toolbar on the same page controls the density of Recent
files and the visibility of File labels. Arrow keys move focus between
commands. Space or Enter applies the highlighted density. Show labels
hides and restores the remaining labels without undoing a dismissal.
The toolbar keeps its position and keyboard focus when the labels hide.
See the `file_options` getter and `change_file_options` handler in
[Gallery](../apps/gallery/src/App.rv).

### Choosing multiple tags

Use `RTagPickerControl` with a named `RTagPickerGroup` of dismissible
`RTag` children and either `RTagPickerInput` or `RTagPickerButton`.
Give the control and its trigger the same accessible name. Put
`RTagPickerList` in the picker's `#list` slot. Use stable, unique values
on each `RTagPickerOption` and its corresponding tag.

Put the primary label in the default slot of `RTagPickerOption`. Use
`#media` for a leading image or avatar and `#secondaryContent` for
supporting text. The media spans both rows when a description is present.
Hide decorative initials from assistive technology with `aria-hidden="true"`.
Prefix matching uses the primary label. With a button trigger, a keyboard
request keeps the active option if it remains in the list. Removing that
option moves the highlight to the first remaining row. Compare the two
reading directions in `examples/tag-picker/src/Details.rv`.

The parent renders the tags and decides which options remain available.
For a controlled picker, bind `:selected-options` and assign the second
argument of `@option-select` to that list. The first argument identifies
the changed value. Retaining the old list rejects the request. Typing
moves the active option by prefix. At the start of an empty selection,
Left reaches the last tag. Delete or Backspace on a focused tag requests
removal once and leaves the key event uncanceled. Enter and Space activate
the tag through the button's click. Focus moves to the next enabled tag,
then falls back to the previous tag or the editor. The parent can still
reject the requested change.

In `Dismiss.rv`, choose One person or Three people and optionally Keep
selected to reject changes. Focus People, press Left to reach a tag and
try each key. History records requests. Bubble records keydown (D), keyup
(U) and click (C). X and Y flag canceled keydown and keyup events.

[Replacement.rv](../examples/tag-picker/src/Replacement.rv) records selection
requests, bubbling input values and the live preedit range. Focus People, type
`b`, press Up, select the text, type `b` again and press Enter. Compare the
selected tag with direct insertion and IME replacement. Also start with a
closed picker and insert `b` without a keydown. Check the DOM option before
and after Enter, and check the accessible list separately.

The default replacement suite has 26 paths. Run `node tag_replacement.cjs --space`
from `tools/reference` for 18 additional paths that distinguish physical
typing, insertion, navigation, cancellation and disabled options. Use the
same Python comparison below with the directory printed by that run.
The example preserves consecutive spaces in its input event log.

From `tools/reference`, run `node tag_replacement.cjs` and keep the printed
directory as `$reference`. Run
`python -B tools/tag_replacement.py $cli $renderer $reference` from the
workspace root. Use a CLI with `ariaActiveDescendant` and
`ariaActiveDescendantId` in its tree results. These fields record the HTML ID
and the mounted instance, including a target in a hidden list. The resolved
`activeDescendant` field describes the accessible relation. CLI833 lacks the
two DOM fields. This comparison checks behavior across four profiles.
Use `tools/tag_picker.py` for layout and screenshots.

Run `python -B tools/tag_picker.py <cli> <ruvis> <reference> --tags` from the workspace root.
Choose one of `--tags` (default), `--button`, `--locked`, `--editing`, `--pointer`, `--caret` or `--press` for the matching reference.
Run `node tag-picker.cjs --press` in `tools/reference` to record pointer down and up separately, including strokes during hover, focus and activation. The press comparison checks the straight side and bottom edges separately from the rounded corners.
For one run of the five App.rv scenarios, append `--include editing <editing-reference> --include pointer <pointer-reference> --include caret <caret-reference> --include press <press-reference>` to the tags command. Each scenario keeps its own four theme and scale variants. Use the same arguments in the same order for offline checks. Run button and locked separately because they have distinct entry files.
For a capture with `capture.json`, append `--recheck <original-run>` to verify the plan, trace, images and reference records without launching the CLI.
The renderer argument checks its path only. Keep the renderer revision separately.
Pass the resulting `pairs.json` files together to `tools/gallery_pixels.py --pairs` for a single regional review.

Try `examples/tag-picker/src/App.rv`, `Button.rv`, `Locked.rv` and
`Widths.rv`. The width example pairs with `examples/tag-picker/width.json`.
It changes the control width and opens the popup again.

## Carousel

Set a width on the parent and give `RCarousel` an accessible label and
a positive `count`. Place the slider inside the viewport. Pair each
card with a navigation button using the same zero-based index. Name
the slider, cards and page controls separately. Use `active-index`
and handle `active-index-change` to control the index, or initialize
local state with `default-active-index`.

In [the standalone example](../examples/carousel/src/App.rv), focus
a page tab, move with Left or Right, then press Enter to select.
The adjacent Circular, Images, Locked and Autoplay examples exercise
wrapping arrows, thumbnails, declined requests and a playback toggle.
The [Review schedule page](../apps/gallery/src/App.rv) places
`RCarouselAutoplayButton` beside the page tabs, outside the viewport.
Focus **Play sessions** and press Space to start. Each session lasts
four seconds. Hover over the slide to pause. Moving away starts a fresh
interval. Press Enter on the toggle to stop. When you return to the
page, the first session is selected and playback is off.

Cards default to the full viewport width. In [Widths](../examples/carousel/src/Widths.rv),
`auto-size` on each `RCarouselCard` lets the content determine its width,
capped at the slider width. Set `gap` on the slider. Several cards can be
visible together. Keep one page tab per card. Press **Switch** to change
direction and resize the window to check which cards remain visible.
Swiping, intermediate animation frames and automatic grouping remain unverified.

## Guided tours

Supply the trigger content and name the dialog on `RTeachingPopover`.
The [basic example](../examples/teaching/src/App.rv) keeps the primary
action open and closes before reporting the secondary action.
Use Tab and Shift+Tab to cycle through the actions and Escape to return
to the trigger. The Steps and Count examples declare the card values in
display order. Listen for `value-change` and `finish` on the carousel.
Reopening an uncontrolled tour starts it at its default value.

## Overflow

Place [the strip](../examples/overflow/src/App.rv) in a sized container.
Give each direct item a stable, unique item ID. Keep pinned commands
visible, assign higher priority to commands that should stay longer,
and share a group ID with a divider to hide it with the last member.
The default safety margin is 10 CSS pixels. The `more` event supplies
the hidden IDs in source order, so the consumer can present their actions.
Include `ROverflowReorderObserver` for keyed reordering at fixed width.
Use `overflow-axis="vertical"` inside a container with a definite height.
Measurements of hidden items reuse the most recent nonzero extent.

## Context providers

The [provider example](../examples/providers/src/App.rv) supplies size,
shape and other defaults directly to descendants. Each provider uses a
single default slot without a wrapper. The inner provider replaces the
outer context and siblings resume the outer values. Set styling and DOM
listeners on the actual controls when providing several children.

In [the table example](../examples/tables/src/Contexts.rv), place the
size provider inside the table so it overrides the default density.
Use an empty header value to mark a heading row. The
[cell consumer](../examples/tables/src/RecordValue.rv) reads the
injected strings `table_row_id` and `column_id` to look up its value.
These providers add no wrappers between native table elements.

In the [form example](../examples/providers/src/Form.rv), the application owns
the title and hint elements. Give their IDs to `RFieldContextProvider`. Each
input needs its own control ID. The input uses intrinsic text width when its
container does not stretch it. Use an explicit width to constrain the row.

`RRadioGroupProvider` accepts a controlled `value` or an initial `default-value`.
Give each independent group a distinct HTML name. The [nested example](../examples/providers/src/Default.rv)
uses the same option values in three scopes. Only the group receiving the
change should update. For a visible group with an accessible name, keyboard
navigation and value updates, use `RRadioGroup`.

[Navigation contexts](../examples/providers/src/Navigation.rv) pass density,
selection and expansion to descendants. The application supplies the new
values when the view changes. Use `RNav` for the usual item selection behavior.
`RNavCategoryItemProvider` exposes `nav_category_item_open` to custom content
such as [CategoryStatus](../examples/providers/src/CategoryStatus.rv).

[Rating items](../examples/providers/src/Stars.rv) use one-based values.
A read-only provider fills a half star when the score is 1.5. Compact mode
fills every supplied item. For an interactive row set `interactive` and a
shared name. Use `step=0.5` for two radio choices per item. A preview
changes the fill while the checked radio still follows the committed value.

## Composing controls without extra wrappers

[Tabs and colors](../examples/providers/src/Options.rv) use bare context
providers for controlled state. Each enabled button is a Tab stop in this
example. Use `RTabList` or `RSwatchPicker` for managed arrow navigation.
[Sections](../examples/providers/src/Sections.rv) demonstrates delegated
requests with application-owned open items. [Headings](../examples/providers/src/Labels.rv)
updates both ends of the accessible label reference in the same render.

## Portal

[Portal](../examples/providers/src/Portal.rv) projects content into a stable
destination outside a clipped ancestor. Use a `#id` string on
`RPortalMountNodeProvider` or set `mount-node` on `RPortal` to override it.
The fallback is `body`. A deferred target can appear later in the same render.
An explicit target uses a layout-transparent wrapper. The default host is
absolutely positioned. Vue injection stays at the declaration site, while
Tab and DOM bubbling follow the destination. Listen to the component click
and stop propagation there when the receiving layout must not also handle it.
Switching between the default and explicit wrapper can remount the slot.

## Context and keyed transitions

[Presence](../examples/providers/src/Presence.rv) keeps one
`rufluent::presence::PresenceGroup<T>` in the parent. Call `update` with
unique string keys and fresh values. A duplicate returns the offending
key and preserves the previous rows. Render the retained keys using
`v-for` and `:key`. Pass the visible and appearing lists to
`RPresenceGroup`. Its default slot adds no layout box. Read the two
injected vectors as shown in [PresenceItem](../examples/providers/src/PresenceItem.rv).

Clone the exit token when a row first starts leaving. On animation end,
call `finish` with that token and refresh the keys. Never look up a new
token by name in a delayed callback. A duplicate completion, a re-entry or
a different group instance invalidates the old token. The demo steps
through these events manually so that screenshots do not depend on a timer.

[Sender](../examples/providers/src/Sender.rv) dispatches an announcement
to the nearest injected target. Send it in a Rust event handler. Delivery
follows release of that handler's state borrow. Direct mode sends each
message to the host. For the shared region use the batch prop as in
[Announce](../examples/providers/src/Announce.rv). The first flush follows
the frame, then pending messages flush at 500 ms intervals. Native tests
can inspect the latest message, urgency and sequence. They cannot confirm
audible speech or recover intermediate messages from the same frame.

[Identity](../examples/providers/src/Identity.rv) demonstrates local ID
prefixes, explicit control IDs, renderer labels and the initial render flag.
Mounted children see the initial flag. The first CLI snapshot can already
show the ready state. Server HTML hydration and browser stylesheet caches
remain outside this native test.

See [menu](../examples/providers/src/MenuScopes.rv),
[grid](../examples/providers/src/GridScopes.rv),
[tree](../examples/providers/src/TreeScopes.rv),
[listbox](../examples/providers/src/BoxScopes.rv) and
[carousel](../examples/providers/src/Pages.rv) for standalone consumers.
Their parents own selection and navigation state. See the
[comparison record](parity.md) for the tested subset of each context.

[BoxValues](../examples/providers/src/BoxValues.rv) shows how a custom child reads
[combobox context](../examples/providers/src/BoxValueLine.rv). Press Tab then Enter
to change the outer values. Click the button to restore them. Nested providers use
their own defaults for omitted inputs. The next sibling reads the outer values again.
The [16-step scenario](../examples/providers/BoxValues.json) checks context delivery.
For visible option selection, pass the selected values to RListboxProvider as in BoxScopes.

## Replaying a context comparison

The `templateReferences` field in [catalog.json](catalog.json) lists
literal template tags in independent examples, the Gallery and the library.
Run `python -B tools/catalog.py --check` after editing those templates.
[ReviewPages](../examples/providers/src/ReviewPages.rv) shows how to
assemble a menu, page controls and a keyboard-trapped help surface.
Run the following from the root after preparing the library, providers
and popovers with the same CLI and renderer. Install the pinned reference
packages first. Substitute the printed suite report path on the last line.

```powershell
& $cli test -p rufluent-providers examples/providers/src/ReviewPages.rv --engine native --ruvis-path $renderer --scenario examples/providers/ReviewPages.json
python -B tools/context_suite.py $cli $renderer --case presence_group --case announce
python -B tools/context_suite.py $cli $renderer --replay $report
```

Omit both case filters to run the full set. Each capture logs the reference
directory and hashes every JSON and PNG file. Replay checks that file set
before running each native comparison. Keep the referenced directories
under `target/rust` alongside the suite output. Each native log points to
its own detailed report. A failure leaves subsequent cases enabled and
makes the overall command exit nonzero.

The accordion, box, grid and label context checks use the original light
document with explicit `webLight` and `webDark` providers. Each runs both
scales in one matrix per provider. The first printed directory contains
the combined report. Its `captures` entries point to the two individual
captures. Use a **child** directory for offline scoring.
Each child also saves `raw-names.json` for literal accessibility name
differences, including spaces that the original group checks trim.

```powershell
python -B tools/accordion_contexts.py $cli $renderer $reference
python -B tools/accordion_contexts.py $cli $renderer $reference --recheck $child
```

The same commands apply to `box_context.py`, `grid_context.py` and
`label_contexts.py` with their own references. For a single provider use
`--provider-theme light` or `--provider-theme dark`. The separate
`--system-theme` comparison retains the original example and changes
the document preference along with the implicit provider. It can change
the exposed canvas outside the provider.

## Dialog focus after dismissal

Prepare the library and `rufluent-dialogs`. From the workspace root run the
capture below. Set `$recording` to the printed directory resolved relative
to `tools/reference` before running the last command.

```powershell
Push-Location tools/reference
node dialog_control.cjs --trailing
Pop-Location
python -B tools/dialog_control.py $cli $renderer $recording --trailing
```

The extra two paths place Next after Allow and a disabled button after
Next. With no opener to restore, the first Tab or Shift+Tab lands on Next.
The next Shift+Tab moves to Allow. Reopening through Open and pressing
Escape returns focus to Open. The six original paths also run.

To compare builds against one recording, also prepare `rufluent-avatar-groups`
and `rufluent-drawers`. Set `$report` to `report.json` in the first command's
output directory. The report keeps failed cases for replay. Omit both
`--case` filters on capture to include the regular and alert dialogs, both
drawer directions and all four avatar scenarios. Each case has its own
browser log, reference hashes and native result.

```powershell
python -B tools/dismissal_suite.py $cli $renderer --case avatar-reverse --case control
python -B tools/dismissal_suite.py $cli $renderer --replay $report
```

## Keyboard events during composition

Run from the workspace root after preparing rufluent and rufluent-events.
The offline Chrome probe records the Name input and Memo textarea.
The Rust test checks the wrapper and form on both key edges. Preventing
the composing arrow in Memo marks the event for subsequent listeners.
The IME still owns the preedit and commit. The probe injects composition
and does not test the operating system candidate window.

```powershell
Push-Location tools/reference
try { $capture = node editing_keys.cjs; if ($LASTEXITCODE) { throw 'Chrome' }; $web = (Resolve-Path $capture).Path }
finally { Pop-Location }
python -B tools/editing_keys.py $cli $renderer $web
```

### Controlled feedback during composition

Use the same packages as the keyboard probe. This separate check records
Name, Memo and Rejected at selection, after each of two preedits, at commit
and on Tab. It compares focus, displayed text and the full event sequence
with React. It also checks the Rust model separately. Name and Memo should
update on commit. Rejected must keep Base and receive just one update request
even after focus moves away. A browser difference still gives a nonzero exit.

```powershell
Push-Location tools/reference
try { $capture = node ime_feedback.cjs; if ($LASTEXITCODE) { throw 'Chrome' }; $web = (Resolve-Path $capture).Path }
finally { Pop-Location }
python -B tools/ime_feedback.py $cli $renderer $web
```

### Explicit editor writes

In [Feedback](../examples/events/src/Feedback.rv), the parent restores its fixed string during each rejected `input`. [ValueWrite](../examples/events/src/ValueWrite.rv) also demonstrates same-value echoes, draft-only rejection and a replacement containing an emoji. Use `event.target().value` for the event snapshot. Read `node.value()` and `node.selection()` on the live element for the latest string and UTF-16 offsets.

With CLI825 and Ruvis a600e11, `node.set_value(&text)` returns whether the host accepted the write. An equal normalized string preserves the selection and composition. A different string ends preedit and collapses the selection at the end. A script assignment alone emits no input or change event. The editor rejects writes to a password field or a detached element, and writes to the same target during `beforeinput`, `compositionstart` or `compositionupdate`. The shared-model test verifies that a multiline value keeps its line breaks when a single-line field displays the same model.

```powershell
Push-Location tools/reference
try { $capture = node ime_write.cjs
    if ($LASTEXITCODE) { throw 'Chrome' }
    $web = (Resolve-Path $capture).Path
} finally { Pop-Location }
python -B tools/ime_write.py $cli $renderer $web
python -B tools/ime_shared.py $cli $renderer
```

### Gallery typography

Prepare rufluent and rufluent-gallery first. This check opens Typography
and measures the 17 named presets and default Text at both scales in both
themes. It compares size, weight and line height against the offline React
capture. It checks that each sample fits the 880 × 640 viewport, that the
sample boxes do not overlap and that height differs by at most one CSS
pixel. The separate type scale example retains its own raster comparison.

```powershell
Push-Location tools/reference
try { $capture = node typography.cjs; if ($LASTEXITCODE) { throw 'Chrome' }; $web = (Resolve-Path $capture).Path }
finally { Pop-Location }
python -B tools/gallery_typography.py $cli $renderer $web
```

### Message bar lifetime

See [the Messages example](../examples/messages/src/App.rv). Leave a
dismissed bar mounted with `:exiting="closing"` until `@exited` fires.
The event has no payload. Only the bar's own exit animation can emit it.
Clear the flag to cancel removal if Retry wins the race. With a direct
`v-if` removal the slot disappears immediately and cannot animate.
For a keyed collection keep pending rows in `rufluent::presence::PresenceGroup`
and call `finish` with the matching exit token after the event.

The default group animates exits only. Use `<RMessageBarGroup animate="both">`
and set `:appearing` on added and reentering bars to request the slide and
fade. Leave initial rows unmarked. Exit takes 250 ms, or 1 ms with reduced
motion. Prepare rufluent and rufluent-messages before this separate check.
It also verifies that Retry before completion keeps the same title association.

```powershell
Push-Location tools/reference
try { $capture = node message_motion.cjs; if ($LASTEXITCODE) { throw 'Chrome' }; $web = (Resolve-Path $capture).Path }
finally { Pop-Location }
python -B tools/message_motion.py $cli $renderer $web
```

To sample the intervening positions, append `--extended` to both the Node and
Python commands above. This adds 50, 125, 150 and 200 ms on uninterrupted
250 ms tracks. The interrupted dismissal still stops at 100 ms. Generate a
fresh reference for this option. Each of the 200 states requires five identical
browser frames and uses the same limits as the 136-state check.

### Tag group action focus

In `RTagGroup`, a primary button and a remove button can be disabled independently.
After a dismissal request the group tries the next enabled action. If none
follows, it searches backwards outside the same interaction tag. The
`examples/tags/src/Actions.rv` fixture keeps the dismissed item mounted so
you can test fallback focus repeatedly. Run `node tag_actions.cjs` from
tools/reference and pass the absolute capture directory to
`python -B tools/tag_actions.py $cli $renderer $capture` from the workspace.

### Tag spacing and text boundaries

Run both native comparisons against the same frozen Tag spacing capture.
Keep the two reports separate. The first uses the original example with
one text node per title. The second mirrors the two adjacent text nodes in
each React size-prefixed title. It writes a derived template under
`examples/tags/target/` and checks that removing the separators restores
the original bytes. Neither comparison changes the visible labels, reference
images, measurement regions or thresholds.

```powershell
python -B tools/tag_spacing.py $cli $renderer $tagCapture
python -B tools/tag_spacing_nodes.py $cli $renderer $tagCapture
python -B tools/picker_spacing.py $cli $renderer $pickerCapture
```

Each command accepts `--recheck <native-directory>` to score a saved run.
Use the separate TagPicker capture for the third command.

## Announcement layout

Run `node announcement_layout.cjs` in `tools/reference` and set `$ref` to the
absolute output directory. From the workspace run
`python -B tools/announcement_layout.py $cli $renderer $ref`. The matrix
captures twelve states in light and dark themes at 1× and 2×. Each image
is reused for the viewport, provider, controls and visible message. At most
1% of pixels per region may exceed 8 channel levels. Edge tolerance is
1 CSS pixel and flat button samples allow one channel level.
Append `--recheck $capture` with the original native output directory to
recompute the scores without compiling. This verifies archived data only.
Run `tools/announcements.py` separately to check the announcement queue.

## Inspect Gallery regions

Run `python -B tools/gallery.py $cli $renderer --matrix --regions` once per build.
Each screenshot is paired with the preceding node snapshot. Keep the four
`*.regions.json` files alongside the PNGs and report. To compare two captures
offline, run `python -B tools/gallery_pixels.py --desktop $before $after --regions`.
The viewer and `regions.csv` show both positions of a moved node. Coordinates
are clipped to the viewport with a four CSS pixel margin. Areas may overlap.
Every RGB change counts for desktop comparisons. Use the full frame for totals.
Node IDs are local to their capture. Equal IDs alone do not prove identity.

## Gallery schedule message

From `tools/reference`, run `node gallery_body.cjs` after installing the pinned
reference packages. Save the printed path as `$web`. Use the output directory of
`tools/gallery.py --matrix --regions` as `$gallery`. From the workspace run
`python -B tools/gallery_body.py $web $gallery`. No host rebuild is needed.

One image per theme and scale contains both empty and populated Fluent Body1
rows. The test compares the section below the overflow row in four Gallery
states. It uses the left edge of the preparation button and the bottom of
More 2 as anchors, keeping the action buttons free to move. The 596 × 116 CSS
pixel strip, message slot and two action buttons each allow at most 1% of
pixels over 8 channel levels. Action edges allow 1 CSS pixel. These checks
overlap. Count affected frames separately from failed assertions. The probe
does not compare the carousel, popover or overflow buttons themselves.

## Reuse Gallery frames for React checks

Run `node gallery-controls.cjs` in `tools/reference` to capture the React sheet. Run `python -B tools/gallery_controls.py <gallery> <reference>` at the repository root with a `gallery.py --matrix --regions` directory and the printed reference directory. Open the resulting `index.html` to compare the original screenshots through local windows. The check does not compile a native host.

Add `--actions` to both commands to include the companion button sheet. This compares 380 local regions across 41 Gallery views and four theme/scale combinations. React lays out adjacent controls, the horizontal Summary field, the Teams preview and the drawer footer under Gallery's parent constraints. Keyboard focus and the native frames are reused.

The controls and panels sheets require `gallery-rows-v1`. Keep older sheets with calibrated offsets for historical diagnosis only. For the measured rows, the report records both control boxes, both row boxes and `rowEdgeError`. It compares absolute horizontal edges, row height and control edges relative to the row within 1 CSS pixel. Vertical packing between rows is independent. Flat Gallery traces provide no parent IDs, so the scorer uses the closest preceding enclosing block wider than the control. A missing block fails the check. These are local checks. Page positioning and native font metrics require separate evidence. Run `python -B tools/gallery_controls_test.py` for the geometry and legacy-reference checks.

Run `node gallery-groups.cjs` from the same reference directory, then `python -B tools/gallery_controls.py <gallery> <groups-reference> --groups` at the root. The shared sheet covers two tab lists, the accordion and three trees. It checks child geometry, accessible names, selection, expansion, disabled state and focus alongside the group pixels. The first tree opens by pointer at the same local coordinates as the Gallery, preserving hover during keyboard navigation.

### Review all Gallery views from existing screenshots

Run these commands in `tools/reference` with the pinned React dependencies and Chrome. Each prints a reference directory.

```sh
node gallery-controls.cjs --actions
node gallery-groups.cjs
node gallery-panels.cjs
```

At the repository root, pass the Gallery directory from `tools/gallery.py --matrix --regions` followed by those three directories in order.

```sh
python -B tools/gallery_review.py <gallery> <controls> <groups> <panels>
```

The review uses 484 local comparisons across 57 views at both scales and themes. It does not compile a host. Open the printed directory's `index.html` to filter by view, scale, theme or failed checks. Keep the sibling source directories for image links. A nonzero exit with a completed report indicates differences outside the existing limits. Missing or inconsistent evidence aborts the review.

To rerun the last sheet only, use `python -B tools/gallery_controls.py <gallery> <panels> --panels`. Its 44 crops include the spin buttons, navigation, toast bodies, grid, theme switch, dialog actions and teaching popover. The keyboard sequence selects the final grid row. The navigation is hidden while capturing that grid, as it is in the Gallery. The calendar toast explicitly omits media. The folder drawer settles before capture and its rendered bounds must match layout within one CSS pixel. The review covers the sampled regions and recorded properties only. It does not compare whole pages to React or exercise every interaction.

Seven browser states per theme and scale cover 31 controls across 18 Gallery views. The sheet uses the same control widths or parent constraints as Gallery, including a 546px container for the search field. Fluent limits SearchBox to 468px at all three sizes. Focused states use separate frames. Each browser frame requires five equal hashes. Crops use native resolution and a 4 CSS pixel margin. The tool checks local geometry, the focus and values of the paired controls, browser roles and labels, three flat samples and the 1% pixel limit. A size mismatch is a failure and skips pixel subtraction. Use dedicated tests for event order, native font metrics and complete accessibility trees.

### Gallery navigation rail

Run `node gallery-rail.cjs` from `tools/reference` to capture the persistent rail with Fluent React. From the repository root, run `python -B tools/gallery_rail.py <gallery> <rail>` with the Gallery matrix directory produced with `--regions` and the printed browser directory. This is an independent diagnostic. It leaves the 484 control checks unchanged.

The same run writes `gaps.json` for the rest of the 220 × 640 CSS pixel rail. It subtracts the union of all 13 React boxes expanded by 4 CSS pixels. A single pixel over one channel level fails the flat background check. In dialog and popover frames the rail includes soft shadows, so the separate gap check rejects any pixel over eight levels and also reports all pixels over one. The original region and stroke limits still apply. Run `python -B tools/gallery_rail_test.py <gallery> <rail>` to verify the gap thresholds.

Each theme and scale uses 13 stable browser frames. The checker reuses each full Gallery image for the title, caption and 11 buttons, including the portions behind the popover, dialog and drawer. It compares keyboard focus states, labels, disabled states, local geometry and pixels. It checks exposed buttons outside modal states, without testing the full accessibility tree. Fixed stroke samples remain strict even under a shadow. Node order is normalized by vertical position because the focused button can paint last. Use the printed `index.html` to inspect identical rail images grouped by reference state and open each full frame. The JSON keeps all 2,964 results. A completed comparison exits nonzero on any difference outside the parity limits.

### Menu text layers

From `tools/reference`, run `node menus.cjs --persist-choices --trace-layers` with Chrome. Allow several hundred MB for the four local traces. Run the usual `tools/menus.py` comparison with `--persist-choices` against this reference. From the repository root, run `python -B tools/menu_layers.py <native> <reference>` with those two output directories. Open the printed directory's `index.html` to inspect the same screenshots by text range. The diagnostic joins single-line menu labels to Chrome compositor snapshots by time, layer ID and baseline order. It checks the original region measurements and propagates the menu failures. LCD eligibility and non-grey counts are diagnostic only. Chrome trace fields are version-dependent.

### Recheck archived menu interactions in groups

From the Rufluent root, set `$index` to a saved menu index (version 1), `$pin` to its trusted SHA-256 digest and `$cli` to the recorded CLI. Set `$renderer` to `git` for the locked Git source or to the recorded local path. The first command scores all groups. The second selects three of them.

```powershell
python -B tools/menu_batch.py $cli $renderer --recheck $index --sha256 $pin
python -B tools/menu_batch.py $cli $renderer --recheck $index --sha256 $pin --include app nested persist-choices
```

The checker reads the CLI binary for its digest. It runs the original scoring code in one Python process and compares the saved main and auxiliary traces, browser samples, image regions and reports. Keep the original fixtures, tools and archived files. The index must record the current Ruvis revision. Include each matrix's `ruvis-pin*.json` and each supplemental tree's `.pin.json` and `.sha256` files in the index. Offline checks use the captured host and trace receipts. Each invocation creates a new `target/rust/menu-batch-*/report.json`. Exit code 0 means every selected group passed. Code 1 means the same discrepancies remain. Code 2 signals an invalid input or a changed result. The checker lists invalid groups separately and continues with the other groups.

### SpinButton precision and update requests

The [bindings example](../examples/spins/src/Bindings.rv) places nine editors on one page. Precision determines the display. A numeric request compares against the original bound value. For example, a value of 1.25 with precision 0 and a minimum of 1 displays 1. Home requests 1. If the parent accepts 1, another Home does nothing. If the parent retains 1.25 or writes back 1.375, Home requests 1 again. With `text-commit`, pressing Enter or leaving the editor compares the original text with the draft.

Run `node spin_bindings.cjs` in `tools/reference` and use the absolute output directory as `$bindingsWeb`. From the repository root, the first command captures four profiles. The second reviews two saved captures in one process. The third also checks their Precision captures. Pair the captures from each workspace in the same order.

```powershell
python -B tools/spin_bindings.py $cli $renderer $bindingsWeb
python -B tools/spin_bindings.py $cli $renderer $bindingsWeb --recheck $old --recheck $new
python -B tools/spin_bindings.py $cli $renderer $bindingsWeb --recheck $old --recheck $new --precision-reference $precisionWeb --precision-recheck $oldPrecision --precision-recheck $newPrecision
```

The batch returns exit code 1 for reproduced differences and 2 for invalid or incomplete evidence or a changed result. Keep the build manifest alongside the original captures. A standalone trace checks the renderer path only.

### SpinButton holds during parent updates

Run `node spin_hold_models.cjs` in `tools/reference` after installing the locked reference dependencies. Use its absolute output path as `$holdWeb`. Each theme and scale uses one page of 26 controls. The harness presses the actual up or down button with a controlled clock and saves the initial and final page only after five identical frames. The browser log retains the intervening actions and any unstable frame sequences.

Run these commands from the workspace root. The first runs the four profiles in one native host. The second accepts any number of existing captures, each from a `spin-holds-*` directory. Duplicate paths run once. Each profile compares 16 states per press, including two observations after release. It samples the buttons in eight of those states. Each of the eight full images supplies 130 padded regions.

```powershell
python -B tools/spin_hold_models.py $cli $renderer $holdWeb
python -B tools/spin_hold_models.py $cli $renderer $holdWeb --recheck $old --recheck $new --archived-sources
```

By default the current source hashes must match. With `--archived-sources`, leave each capture in its original workspace under `target/rust`. The command verifies that workspace's three component and fixture files, and requires the current HoldModel entry and reference script to match. Keep the build manifest and renderer revision with the results. A renderer path alone cannot identify a commit. In `tools/reference`, `node spin_hold_models.cjs --recheck $holdWeb` checks all four sets of browser records, including the saved frame attempts, without opening a browser.

The first printed path contains a batch report. Exit 0 means a strict pass, 1 means differences and 2 means incomplete or invalid evidence. Rechecking uses saved actions, images and native traces. It does not run the compiler or the native host.
