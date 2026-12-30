# Optional Fluent helper references

Run in `tools/reference` with the installed project dependencies.

```sh
node images.cjs --fluent
node sliders.cjs --fluent
```

Each invocation prints its new capture directory under `target/rust`.
Only the optional mode uses the Fluent Button helpers. The default commands
keep the native HTML buttons and original pointer behavior. Both modes
retain all control snapshots, assertions and five consecutive matching
screenshots per sampled frame.

- Images uses Tab to reach Switch, then Enter and Space to switch between
  loaded, failed and restored. The keyboard focus indicator stays visible.
  The resource log is the same as in the original scene.
- Sliders retains the original keyboard, drag and focus sequence. It clicks
  at the previously recorded native coordinates (146,239) for both step
  changes, after verifying the hit target. The unstyled log span shows the
  count and last model request, input and change values. The raw browser
  log keeps document capture before the React request.

The enhanced records retain the original keys and add `helper`, `visible`,
`focused`, `background` and `domEvents`. The first two contain CSS geometry,
computed typography, colors, focus and hover. Images also records `keys`.
Sliders records the actual pointer `hit` and `consumed` actions per state.
The browser runs offline in the requested theme and device scale. Use a
matching native fixture for comparisons. Browser assertions do not measure
native parity. Keep the original component and tick checks, the independent
4 CSS pixel padded helper and log checks, and the per-frame limit of 1% of
pixels differing by more than 8 in an RGB channel.
