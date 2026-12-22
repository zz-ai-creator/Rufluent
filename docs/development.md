# Development

The workspace member in `crates/rufluent/` exposes its public modules through `crates/rufluent/src/lib.rs`. Keep the original SVG files in `crates/rufluent/assets/branding/`. Cargo embeds them at build time, so consumers need no runtime assets directory.

Add runnable consumers to `crates/rufluent/examples/` and public API checks to `crates/rufluent/tests/`. Run these checks before submitting changes.

```sh
cargo fmt --check
cargo clippy --all-targets -- -D warnings
cargo test --locked
cargo doc --no-deps
```
