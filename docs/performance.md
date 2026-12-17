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
