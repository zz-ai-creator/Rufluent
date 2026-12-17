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
