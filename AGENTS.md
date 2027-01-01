# Rufluent

These instructions apply to Rufluent components, examples, documentation and tests.

## Local Cargo builds

- For component edits run `python -B tools/dev.py -p rufluent-buttons -p rufluent-badges` with the same consumer list. This prepares and builds affected consumers only. After cleaning, switching Cargo targets or when you need every listed executable, add `--all-targets`. Keep full preparation for acceptance. The local dev command may rebind stateless getter implementations and compile only referenced factories. Buttons and Badges opt into the shared development host. Never export RUFLUENT_SELECTED_VIEWS or RUFLUENT_DEV_HOST globally. Use ordinary Cargo for full-library checks.

- From this repository root run `cargo ui-dev` for daily work (locked, incremental, no debug symbols). Use `cargo ui-debug` for full symbols in the separate `dev-debug` directory. Both keep debug assertions. Run the preparation steps in docs/development.zh-CN.md first. Append explicit consumers, for example `cargo ui-dev -p rufluent-buttons`. Use sibling Ruvue and Ruvis checkouts matching the workspace pins.
- Let Cargo validate its own fingerprints and lockfile. Never copy fingerprints or force reuse across feature sets. Workspace configuration is discovered from the working directory, so change to the project root before invoking Cargo. Explicit environment overrides still apply. Keep release and acceptance gates separate.

- Use standard Cargo commands from the workspace root. Optional local RuCache installations share dependency artifacts across worktrees of the same repository and isolate workspace builds by source fingerprint. Keep machine paths and cache setup outside the repository.
- Preserve explicit target directories, host provenance and isolated CI/release checks. A cache hit never replaces testing. With RuCache, use `RU_CACHE_TRACE=1` to inspect routing or `RU_CACHE=off` to bypass it.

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
