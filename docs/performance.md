# Performance workload

[简体中文](performance.zh-CN.md) · [Native entry](../examples/performance/App.ruvue) · [React entry](../tools/reference/performance.jsx) · [Browser data](../catalog/performance-react.json)

Use an 800 × 600 light window at 1×. Search occupies the first 32 logical pixels. The remaining 568 pixels scroll over 100 keyed button rows of height 32. Start with Row 001 through Row 100. Each activation toggles all prefixes between Row and Item without changing IDs. The last row holds the script thread for 100 ms before the update.

Run `npm ci` then `node performance.cjs` in tools/reference with Chrome installed. The browser uses the production bundle and one fresh headless Chrome process. Launch excludes bundling. The first page and three subsequent pages share a context. Page readiness spans page creation, bundle injection, fonts and two animation callbacks. This does not establish cold disk startup or first presentation.

Each page records one second of idle CDP metrics, ten 160 px scrolls down and ten back up, ten individual key presses in Search, a click at (400, 48), a scroll to 2632 px and a click at (400, 584). Scroll uses DOM scrollBy. Action times include driver transport and two animation callbacks. The final sample includes both blocking and the batch update. JS heap excludes browser process memory. These timings cannot establish presentation latency, dropped frames, GPU throughput or native performance parity.

Run the native [smoke scenario](../examples/performance/test.json) with each engine before profiling.

```sh
"$RUVUE" test examples/performance/App.ruvue --backend ruvis --ruvis-path "$RUVIS" --engine quickjs --scenario examples/performance/test.json --json
```

Run `node performance.cjs full` for the separate [full trace](../catalog/performance-full-react.json). Each page scrolls down 82 times by 32 px and once by 8 px, reverses the sequence, types 100 a characters and clicks the first row 100 times. Each update checks every label. Finally the page scrolls to the bottom and activates row 100 to stall and update again.

## Full Chrome trace

Run `python tools/performance.py` to recompute both traces. Chrome 159.0.8154.59 took 458.42 ms to launch. Action columns show the median and nearest-rank P95 for each page. All timings are in ms. The JS heap measured 6.56–6.58 MiB after one second of idle time.

| Page | Ready | Scroll | Edit | Batch | Stall action |
|---|---:|---:|---:|---:|---:|
| 1 | 583.52 | 10.10 / 15.45 | 13.90 / 14.17 | 17.82 / 18.64 | 120.34 |
| 2 | 160.76 | 9.94 / 10.60 | 13.88 / 14.37 | 17.68 / 22.41 | 121.80 |
| 3 | 161.56 | 10.14 / 15.55 | 13.87 / 14.70 | 17.95 / 18.56 | 121.89 |
| 4 | 169.90 | 9.90 / 15.43 | 14.06 / 24.01 | 17.96 / 25.12 | 118.55 |

## Paint diagnostics

Run from the workspace root with Python and Pillow. Replace CLI and RUVIS with the executable and renderer source directory. Use a separate run per engine.

```sh
python tools/performance_fixtures.py
python tools/performance_fixtures.py --check
python tools/performance_visual.py CLI RUVIS quickjs
python tools/performance_report.py quickjs
```

The generated variants live under `.local/m10/performance`. The baseline restores the Button blob from 6a2fd2c and control uses current sources with local imports. Both must match the real app exactly at all ten RGB captures. The other variants isolate transparent fill, transparent stroke, square corners, clipping, transparent text and empty text respectively. Transparent ink may still require shaping and rasterization. Only the editor and row boxes are invariant, not the empty glyph run.

Each run checks the editor, every updated row and both ends after recovery, including the ordered button payloads and retained input. Raw steps and PNGs remain in the visual output directory. The report lists pixel counts in reference frame order. These checkpoints measure correctness only. They do not measure frame latency or prove scrolling during the stall.

Run `python tools/performance_candidate.py CLI RUVIS quickjs` with a candidate build after capturing the reference. This checks all ten RGB frames against the saved original application and saves any pixel differences. Use `v8` throughout for the second engine.

## Windows desktop accessibility

Use the ordinary desktop executable built from the [performance entry](../examples/performance/App.ruvue). The UIA client runs in a separate process. It requires Windows x64, .NET Framework 4.x with WPF and Python. Run from the repository root. Choose a new JSON path per attempt.

```powershell
python tools/desktop_uia.py --build-only
python tools/desktop_calibrate.py
python tools/desktop_uia.py --pid 1234 --out .local/m10/desktop/inspect-01.json
python tools/desktop_uia.py --binary $app --exercise --out .local/m10/desktop/run-01.json
```

Replace 1234 with the target process ID or set $app to the ordinary desktop executable. The PID form leaves the process running. The binary form starts and closes a disposable instance. Run each engine and renderer separately outside timing runs. Verify renderer selection and fallback from host evidence. UIA does not identify the GPU.

Inspection requires one visible Performance window owned by the target, a Search edit with an empty ValuePattern and the first 17 fully visible row buttons. A partially visible row and system chrome can increase the counts. Exercise requests focus through UIA, posts key messages to that window only, checks 7, Backspace, Tab and Space, and invokes Item 001 through InvokePattern. It checks the renamed buttons, focus and event notifications independently. Keep the target untouched during this sequence. The UIA focus subscription filters events by process. No global keyboard or mouse input is synthesized.

Calibration uses a separate WPF application and a negative control with an incorrect accessible name. Keep calibration output separate from application evidence. Missing checks after an early failure remain unverified. Window messages cannot demonstrate physical keyboard input, IME composition, screen reader speech or presentation latency. The emitted application callbacks have a separate [native scenario](../examples/performance/test.json).

### Desktop matrix

Pass a directory containing the four build and package audit JSON pairs, the packaged applications, and a lib directory with the frozen component sources. File names follow build-fluent-ENGINE-RENDERER.json and audit-fluent-ENGINE-RENDERER.json. Use quickjs and v8 with software and gles. The default source comparison uses the working tree. Pass the same `--revision COMMIT` to both matrix commands for a frozen Git revision. The first command does not compile or start a window.

```powershell
python tools/desktop_matrix.py $builds --verify-only
python tools/desktop_matrix.py $builds --out .local/m10/desktop/run-02
python tools/desktop_report.py .local/m10/desktop/run-02
```

The runner checks the source files, executable and packaged DLL digests, then launches each application separately. Each run keeps its own manifest, result files and summary. A focus property change alone cannot pass the dedicated UIA focus event check. A failed action and an action never attempted are reported separately.

Add `--pair-host` to require matching result-fluent-ENGINE-RENDERER.json files. For each binary the verifier checks the first process and five repeats for the same workload, renderer, 800 × 600 window at 1× and completion counters. This associates separate timing runs with the UIA binary. Only timing runs provide renderer diagnostics.

The keyboard probe holds each window key down for 80 ms before posting key up. The diagnostic option `--exercise --immediate` queues both messages consecutively. It is excluded from the formal matrix. Compare keyboardValue with valueLength and focus state to separate a missing character from lost focus. Managed UIA focus callbacks, native UIA focus callbacks and HasKeyboardFocus property changes are recorded independently.

### Windows desktop results

[Recorded UIA results](../catalog/desktop-uia.json) cover four binaries from the frozen f7aa976 sources. Each matched its corresponding desktop timing executable by SHA-256. The 800 × 600 window exposed Search as an Edit and 18 row buttons including a partially visible last row. All four combinations passed typing, Backspace, Tab, Space, focus retention, InvokePattern, and name and value notifications. The Search and Row 001 HasKeyboardFocus changes were received. The dedicated focus events were missing on both managed and native UIA listeners for both targets. All four configurations therefore remain open. IME and screen reader output remain unverified.

The separate QuickJS software sequence used 0, 80, 80 and 0 ms between key down and key up. The observed field lengths were 0, 1, 1 and 0. This isolates a message ordering sensitivity. It does not establish a physical keyboard fault. To retain both results in one file, use `--catalog NEW.json --timing A.json B.json C.json D.json` on the report command, supplying the four trial files in order. A failing matrix still produces a report and exits nonzero.

### Listener registration order

The [follow-up focus study](../catalog/desktop-focus.json) retains all 16 application launches. It uses the same four binaries as the initial matrix. The native listener subscribes before the first tree query in both modes. With `--listen-first`, the parent waits for both subscriptions to complete before starting the target. In the other mode the client attaches to an existing window. The probe independently queries the focused element and records callbacks before filtering by process and name.

Native UIA reported Search and Row 001 in all 16 traces. The managed listener recorded both target names in all eight pre-launch traces and none of the eight post-launch traces. One pre-launch trace recorded the names after the assertion deadline. A separate pre-launch run lost button focus during the batch update. One post-launch trace stopped at Tab. The complete checks passed on six of eight pre-launch runs and zero of eight post-launch runs. These observations do not establish reliable delivery for clients that attach later. The earlier [initial matrix](../catalog/desktop-uia.json) subscribed after querying the tree and remains a separate failure record.

New probe runs record managedRouting counters for callbacks before the PID is known, other processes, unavailable elements, target matches and cache errors. These counters never substitute for the two named focus events. Earlier captures lack this breakdown.

Run the following outside timing sessions. The matrix and comparison commands return nonzero on failed checks. Retain each directory even when its checks fail. Use a fresh directory for every attempt.

```powershell
$common = @($builds, '--revision', 'f7aa976', '--pair-host')
python tools/desktop_matrix.py @common --listen-first --out .local/m10/desktop/a1
python tools/desktop_matrix.py @common --out .local/m10/desktop/b1
python tools/desktop_matrix.py @common --out .local/m10/desktop/b2
python tools/desktop_matrix.py @common --listen-first --out .local/m10/desktop/a2
python tools/desktop_focus.py .local/m10/desktop/a1 .local/m10/desktop/b1 .local/m10/desktop/b2 .local/m10/desktop/a2 --out .local/m10/desktop/focus.json
```

### Candidate window retest

The [initial run](../catalog/desktop-focus-candidate.json) and [exclusive foreground repeat](../catalog/desktop-focus-quiet.json) use the same four rebuilt binaries, frozen f7aa976 example and probe. Each series registers before, after, after and before launch. Every round covers QuickJS and V8 with software and GLES. Keys are held for 80 ms. All 21 checks are required.

The first series passed 11/16 launches. Space failed to change row names twice. The editor lost focus after input twice, including one failed Backspace. One launch failed to focus the editor. Skipped checks are recorded as missing. The exclusive foreground repeat passed 16/16, including 8/8 late attachments. Both native and managed listeners recorded Search and Row 001. Foreground ownership was sampled only before input, so the cause of the initial failures remains uncertain.

This covers a single probe registering both listeners before its first tree query. Attachment after another client traverses the tree, IME composition and screen reader output remain unverified. Timing results from earlier binaries do not apply to these builds.
