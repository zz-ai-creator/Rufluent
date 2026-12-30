# Rufluent

These instructions apply to Rufluent components, examples, documentation and tests.

## Component design

- Follow [the component design standard](docs/design.md). Use Fluent UI React v9 as the reference for appearance, defaults, interaction and accessibility.
- Preserve named public components with the R prefix. Share templates, CSS, tokens and Rust behavior across variants, including typography presets.
- Use CSS for design, layout and visual states. Prefer semantic HTML for controls, keyboard behavior, focus and form participation.
- Preserve native HTML and DOM event types, timing, targets, propagation and cancellation. Forward the original event. Keep component notifications and model updates distinct from native events.
- Use Vue template conventions for composition, slots, listener forwarding and model binding. Use Rust Web APIs for additional interaction logic.

## Verification

- Follow [development instructions](docs/development.md) and [parity criteria](docs/parity.md). Check affected public imports, examples and Gallery interactions.
- Compare against stable browser references. Record uncovered cases and failures. Avoid sample-specific visual offsets and preserve acceptance thresholds.
- Keep generated artifacts, build caches, temporary files and test evidence under the ignored `target/` directory.
