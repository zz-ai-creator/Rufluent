# Cargo packages and Gallery

[简体中文](gallery.zh-CN.md)

The [library manifest](../crates/rufluent/Cargo.toml) publishes component names through a [static index](../crates/rufluent/src/index.ts). The [Gallery](../apps/gallery/src/App.ruvue) is a separate application with a normal Cargo dependency. It imports components by name. No application entry, TypeScript runtime or file-copy task is needed in the library.

## Run from the workspace

Use an M11-capable Ruvue CLI with a matching Ruvis checkout. Add `--ruvis-path PATH` when the backend is outside the default search path. The optional Rust launcher accepts the RUVUE and RUVIS environment variables.

```sh
ruvue metadata --workspace --json
ruvue check -p rufluent --json
ruvue run -p rufluent-gallery
ruvue test -p rufluent-gallery --engine quickjs --json
ruvue test -p rufluent-gallery --engine v8 --scenario apps/gallery/pointer.json --json
python tools/package_surface.py ruvue
```

Search by component name or category. Tab from the search box to a matching result and press Enter. Choose System, Light or Dark to change the preview. Disable examples leaves navigation active. The Fields page retains edited values across pages. The Options controls share one model. Status uses the action count. Typography provides English, Chinese, Japanese and Arabic samples. The Arabic preview sets direction on the heading region only. These samples do not localize the application shell or verify system font fallback.

## Consume from a sibling package

```toml
[dependencies]
kit = { package = "rufluent", path = "../Rufluent/crates/rufluent" }

[package.metadata.ruvue]
entry = "src/App.ruvue"
```

After adding, removing or renaming component dependencies in a project created with `ruvue new`, run `ruvue sync` before `cargo check`. This updates only the unmodified starter `src/lib.rs` with anonymous imports for direct component packages resolved for the current host. For custom Rust targets, add `use kit as _;` manually.Basic controls work independently. Wrap the page in `RTheme` for shared layout, typography and colors.

```vue
<script setup lang="ts">
import { RTheme, RButton as Action } from "kit"
const count = ref(0)
function increment(label: string) { count.value++ }
</script>
<template>
  <window width="320px" height="160px">
    <RTheme>
      <Action label="Add" @pressed="increment"/>
      <text>{{ count }}</text>
    </RTheme>
  </window>
</template>
```

RTheme provides the CSS variables used by the controls. Use RText for Fluent typography and `<text>` for the built-in primitive. RFieldSurface and RMenuItemSurface are private. RSpinButton is experimental and outside the public index. The index includes partial implementations. See the [inventory](../catalog/inventory.json) for coverage.

The [package check](../tools/package_surface.py) verifies packaged exports and notices and compiles an isolated consumer with both aliases. It also checks that a private import fails. Rust source constants remain available for existing Rust consumers. The Gallery uses the index directly. Cargo resolves the dependency source, which must contain the referenced files at compile time.

[Keyboard](../apps/gallery/smoke.json) and [pointer](../apps/gallery/pointer.json) scenarios exercise the same state changes with different search result activation. The [standalone comparison fixtures](../apps/fixtures) remain outside the Gallery package. They preserve direct source imports for the earlier measurements.

Run `python tools/gallery_checks.py ruvue --ruvis-path ../Ruvis` from the workspace root to regenerate the [Gallery results](../catalog/gallery.json). The check compares both engines across seven captures and verifies the ordered event payloads for both input paths. The language samples cover text and direction only. They do not test application translation, IME composition or font coverage.
