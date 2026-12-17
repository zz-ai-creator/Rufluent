# Language and fonts

English · [简体中文](locale.zh-CN.md)

Slint owns component bindings and themes. The host discovers the system UI language and checks installed fonts at runtime. Do not compile a developer's locale into an application.

## Slint

```slint
import { FluentFonts, RText } from "base/typography.slint";
import { RSwitch } from "base/switch.slint";
export { FluentFonts }

export component Example inherits Window {
    in-out property <string> system-lang <=> FluentFonts.system-lang;
    in-out property <string> app-lang <=> FluentFonts.app-lang;
    VerticalLayout {
        RText { text: "你好，Rufluent！"; }
        RSwitch { text: "自动保存"; }
        RText { text: "設定"; lang: "ja-JP"; }
    }
}
```

Set `FluentFonts.app-lang` once for a fixed application language. Without an adapter, Slint 1.19.1 cannot enumerate Windows fonts. The default base face and renderer fallback apply. Run `./gallery.ps1 locale` to pass the Windows UI language to the preview. For `--load-data`, spell the root property `system-lang`.

## Windows Rust host

Include [host/locale.rs](../host/locale.rs) as the crate-root locale module and re-export FluentFonts from the Slint entry point. Reuse the detection result across windows and install the bindings on each window before showing it.

```rust
use slint::ComponentHandle;
let settings = locale::SystemText::detect();
let ui = Example::new()?;
locale::install_system_text!(ui.global::<FluentFonts>(), settings);
ui.run()?;
```

The adapter uses GetUserDefaultUILanguage, which may differ from regional formatting preferences. It checks family names and representative glyphs and rejects silently substituted fonts. Use `locale::first_supported` for custom preferences and BMP samples. Font probing happens during configuration. Script detection runs on text changes. Missing fonts, non-BMP characters and complex scripts still depend on renderer support.

## Precedence

1. A control's explicit language wins over a local provider, then app-lang, then system-lang. Clear app-lang to restore the system default.
2. Explicit font-family overrides font-context, Scoped.ui-font, the theme and the base language mapping. Numeric, icon and monospace styles have separate rules. Verify coverage before forcing a family.
3. ASCII uses Segoe UI by default. Simplified Chinese, traditional Chinese, Japanese and Korean use Microsoft YaHei, Microsoft JhengHei, Yu Gothic and Malgun Gothic respectively when available. The Windows adapter detects script hints on English systems. Ambiguous Han text defaults to simplified Chinese for font selection only.

Run `node tools/provider.cjs path/to/page.slint.in` for nested providers and local wrapper components. Raw Slint uses global defaults directly. Bind local context explicitly in raw files. Ordinary containers do not propagate arbitrary properties.


## Checks

- `node reference/locale-provider.cjs` checks 32 font bindings across 29 component types and six locales, including runtime overrides and numeric displays with and without local units.
- `node reference/provider.cjs` checks nested scope and direction. Run `node reference/theme.cjs --check` for generated sources.
- `python -X utf8 reference/locale-probe.py` checks missing fonts, mixed text and runtime changes on a private desktop. Install Rust, Pillow and a font covering the Chinese sample. Results go to .local/locale-*/.

### Form controls

```powershell
[IO.File]::WriteAllText("$PWD/.local/forms-lang.json", '{"system-lang":"zh-CN"}', [Text.UTF8Encoding]::new($false))
.local/bin/slint-viewer.exe --edition 1.19 --style fluent --backend winit-skia-software --load-data .local/forms-lang.json --screenshot .local/forms-lang.png reference/locale-forms.slint
```

### Navigation and feedback

The sample sets app-lang once. Check breadcrumbs, tabs, badges, links, message bars, spinners, dividers and dialog content. Explicit label-font-family wins for spinner captions.

```powershell
.local/bin/slint-viewer.exe --edition 1.19 --style fluent --backend winit-skia-software --screenshot .local/locale-nav.png reference/locale-nav.slint
```

### Data views and scaling

Accordion headers and panel bodies resolve their fonts separately. The provider compiler derives label-runs and body-runs for literal entries, plus label-flow and body-flow for wrapping. Dynamic models can supply the same fields. The left-to-right layout measures the wrapped text to size each block. In RTL panels the compiler marks simple left-to-right labels and bodies with label-ltr and body-ltr so single-line CJK and Latin spans keep their fonts and align right. Mixed-direction text and wrapped RTL use paragraph shaping. For literal strings with explicit line breaks, the compiler supplies label-paragraphs and body-paragraphs. Each AccordionParagraph contains text, runs and flow. The compiler records label-source and body-source separately. When the text changes, the control ignores stale runs, wrapping, direction hints and paragraph data for that field. It uses native text layout until matching data is supplied or the original text returns. For manually populated models, set each source to the text used to compute its hints. An empty source leaves synchronization to the caller. Each paragraph wraps independently and an empty paragraph preserves one line of vertical space. The React fixture uses line breaks in the header and body and checks the blank line and the next header. The Arabic wrapping adjustment uses the ar locale and excludes ASCII and marked LTR bodies. The fixture includes Arabic with Latin words and digits, and a separate right-aligned Chinese and English panel. The narrow fixture checks the bounds of two title lines and two body lines within one physical pixel of React.

Tree names, descriptions and side text resolve separately. Table cells also resolve their main text and description independently. List records with an explicit family use their own line metrics.

Run `python -X utf8 reference/locale-data.py` with Windows, Chrome, NumPy and Pillow. The native probe dispatches scaling events at 100%, 125% and 150% and checks physical dimensions. It measures margins in 36 regions and compares those plus two complete tree rows per scale with React 9.75.0. All 114 RGB mean absolute errors must be below 10. The 125% capture aligns physical coordinates without resampling the half-pixel difference at the blank bottom edge. Inspect glyphs manually alongside .local/locale-data-scores.csv.

## Live text updates

For literal RText and Persona strings the provider compiler ties the generated font runs, flow and text positions to the displayed value. Changing a string turns off its old hints independently. Restoring the string reuses its original layout. Persona uses primary-text even when its default comes from name. Manually supplied models still need to be updated by the application.

Run `python -X utf8 reference/text-live-hints.py` to compare live changes with fresh instances and restored pixels with the initial frame at 100%, 125% and 150%. This checks native rendering consistency. Use `./verify/text-lcd.ps1 -Mixed` for the 48 Persona regions compared with React. The stock viewer and optional Windows RGB renderer have separate scores. The RGB threshold applies to the latter.
