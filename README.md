# Rufluent

English · [简体中文](README.zh-CN.md)

Rufluent is a native Slint 1.19.1 component library targeting Fluent UI React v9 9.75.0. Work is in progress. See the coverage inventory for implementation entry points and the development guide for verification limits.

- [Design system, API and development guide](DESIGN.md)
- [Theme and typography](docs/15-theme.md)
- [Language, fonts and Windows integration](docs/locale.md)
- [UTF-8 and text handling](docs/encoding.md)
- [Component inventory](catalog/coverage.md)
- [Icon sources and license](icons/README.md)

## Slint quick start

Use a complete [Rufluent](https://github.com/zz-ai-creator/Rufluent) source tree. Create Demo.slint in the directory containing [base](base/), [tokens](tokens/) and [icons](icons/). The Rust crate alone does not include these components.

```slint
import { RFluentButton } from "base/fluent-buttons.slint";

export component Demo inherits Window {
    RFluentButton { label: "OK"; }
}
```

Install slint-viewer and run `./gallery.ps1 buttons` for live previews. Install the comparison tools with `npm ci --prefix reference`.

## Rust crate

For the unpublished development version, use a path dependency such as `rufluent = { path = "../Rufluent", version = "=0.1.0-alpha.2-dev" }`.

Add `rufluent = "=0.1.0-alpha.1"` to the dependencies in Cargo.toml. This alpha contains dependency-free avatar helpers. Import the Slint source separately from the repository.

```rust
use rufluent::avatar::{colorful, initials, COLORS};

assert_eq!(initials("Ada Lovelace", 32, false), "AL");
assert_eq!(initials("Ada Lovelace", 16, false), "A");
assert_eq!(initials("Ada Lovelace", 32, true), "LA");
assert!(COLORS.contains(&colorful("user-42")));
```

Pass the display name, avatar size and right-to-left flag to `initials`.
An empty result indicates that the UI should use a fallback, such as a
generic profile icon. Use a stable user ID with `colorful` to select a
palette name consistently across sessions.

## License and distribution

New Rufluent material in this development version is offered under the [Ru Attribution License 1.0 (RAL-1.0)](LICENSE) to the extent authorized by its rights holders. You may use, modify, redistribute and sell it royalty-free, including in closed-source commercial products. Keep the copyright notices and complete license with covered material. Your own application code can retain its own terms.

When distributing a GUI built with covered Rufluent components externally, show `#Rufluent` clearly in About, settings, technical credits, a splash screen, the official website or the public download page. For example, an About dialog can say “Built with #Rufluent”. Use `#Ruvue #Rufluent` when both licenses apply. This also covers free and open-source GUIs and generated UIs. Pass the requirement on to distributors. No permanent watermark is required. Personal study, internal development and testing without external distribution require no visible tag.

The [published 0.1.0-alpha.1 crate](licenses/rufluent-0.1.0-alpha.1.txt) and [earlier MIT copies](licenses/rufluent-mit.txt) retain their MIT grants. Avatar rules are adapted from [Microsoft Fluent UI](licenses/microsoft-fluentui.txt). Preserve third-party licenses and notices. Comply independently with the [applicable Slint terms](https://slint.dev/legal/), including attribution and distribution requirements. Project tags do not replace them. See [distribution boundaries](DESIGN.md#distribution-boundaries).

## Background checks

Run `node reference/check-gallery.cjs` to validate names, the documentation examples and Gallery compilation. Run `pwsh -NoProfile -File verify/encoding.ps1 -Headless` for multilingual text round trips. Both run without opening a window. Check glyph coverage separately with a native rendering test.
