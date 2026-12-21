# Rufluent

[简体中文](README.zh-CN.md)

[Cargo & Gallery](docs/gallery.md)

Rufluent is an experimental Rust workspace for Fluent UI components built with Ruvue and CSS Lite. The reference is [Fluent UI React 9.75.0](catalog/react-v9.json). The first three pilots are under evaluation.

Explore [Web, Teams, Teams v2.1 and high contrast](examples/themes/App.ruvue). The [Rust theme API](crates/rufluent/src/theme.rs) exposes 459 tokens per theme and 17 typography styles.

```sh
cargo test --workspace --locked
cargo run --locked -p rufluent-gallery
```

The Gallery builds [App.ruvue](apps/gallery/src/App.ruvue) with ruvue-build and starts it through `ruvue::run!()`. Cargo fetches the pinned Ruvue revision and its Ruvis dependency automatically. See the [pilot guide](docs/m10.md) for headless execution, [component sources](crates/rufluent/components), [standalone RButton](examples/button/App.ruvue), [inventory](catalog/inventory.json) and [measurements](catalog/pilot.json).

[Pilot acceptance](docs/m10-acceptance.md) · [Forms and foundations](docs/m10-7.md) · [Performance](docs/performance.md)

Import controls with the R prefix, for example RButton, RInput, RText and RRadioGroup. See `rufluentExports` in the [inventory](catalog/inventory.json) for the name mapping. The built-in elements are `<window>` and `<text>`.

## License

Rufluent is available under the [MITNC-1.0 License](LICENSE). Keep the copyright notice, permission notice and Section 2 with copies or substantial portions. No visible branding is required. Preserve applicable [third-party notices](licenses). Keep the [Fluent System Icons notice](crates/rufluent/icons/LICENSE.txt) with the [original assets](https://github.com/microsoft/fluentui-system-icons/tree/acc9fdaa5aa29883ff9acf9b5c944c18d2eb7331/assets).

[Component architecture and acceptance](docs/refactor.md)
