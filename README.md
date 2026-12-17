# Rufluent

[简体中文](README.zh-CN.md)

Rufluent is an experimental Rust workspace for Fluent UI components built with Ruvue and CSS Lite. The reference is [Fluent UI React 9.75.0](catalog/react-v9.json). The first three pilots are under evaluation.

Explore [Web, Teams, Teams v2.1 and high contrast](examples/themes/App.ruvue). The [Rust theme API](crates/rufluent/src/theme.rs) exposes 459 tokens per theme and 17 typography styles.

```sh
cargo test --workspace --locked
cargo run --locked -p rufluent-gallery
```

The launcher checks [App.ruvue](apps/gallery/App.ruvue) with the Ruvue CLI. Set RUVUE to the CLI path and RUVIS to the Ruvis checkout. Pass `-- render` to capture a preview. See the [pilot guide](docs/m10.md) for headless execution, [component sources](crates/rufluent/components), [standalone Button](examples/button/App.ruvue), [inventory](catalog/inventory.json) and [measurements](catalog/pilot.json).

[Pilot acceptance](docs/m10-acceptance.md) · [Forms and foundations](docs/m10-7.md) · [Performance](docs/performance.md)

## Previous implementation

Slint development is frozen. Use the [snapshot guide](legacy/slint/README.md) from its directory or check out [c83f75d](https://github.com/zz-ai-creator/Rufluent/tree/c83f75d1b8cdda27f7704ea913a2a5af52687e8e) for the original layout. The current workspace has no Slint dependency or path adapters.

## License

[Ru Attribution License 1.0](LICENSE) applies to covered code. Display #Rufluent for externally distributed GUIs as specified there, or #Ruvue #Rufluent when both apply. [Earlier grants and third-party notices](licenses) remain in effect. Keep the [Fluent System Icons notice](crates/rufluent/icons/LICENSE.txt) with the [original assets](https://github.com/microsoft/fluentui-system-icons/tree/acc9fdaa5aa29883ff9acf9b5c944c18d2eb7331/assets).
