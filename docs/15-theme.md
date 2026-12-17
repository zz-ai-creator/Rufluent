# Fluent UI React v9 theme verification

English · [简体中文](15-theme.zh-CN.md)

Use the actual exports of @fluentui/react-components 9.75.0. The upstream [Theme stories](https://github.com/microsoft/fluentui/tree/b29f101ff16f832aa1aaf4514ebdab75b9b70cb2/packages/react-components/react-theme/stories/src/Theme) are under reference/stories/Theme. [Theme Designer](https://github.com/microsoft/fluentui/tree/b29f101ff16f832aa1aaf4514ebdab75b9b70cb2/packages/react-components/theme-designer/src) sources are under reference/vendor. Keep the [Microsoft license](../licenses/microsoft-fluentui.txt), icon licenses and individual source notices. Generate icons on demand from @fluentui/react-icons 2.0.344.

## Reproduce

Use PowerShell 7, Slint viewer 1.19.1, Chrome, Node, Python and Pillow. Set SLINT_VIEWER to override the viewer path. Run commands from the repository root and close each interactive preview before starting another.

~~~powershell
npm ci --prefix reference
npm --prefix reference run theme
./gallery.ps1 theme
./gallery.ps1 designer
./verify/theme.ps1
node reference/build.cjs
~~~

The official reference is .local/official.html. The local shell supplies navigation. Use .local/theme.html for search and export. The native theme page lives in gallery/only-theme.slint. Its standalone designer reuses the Node palette algorithm. Product controls do not require Node.

| Section | Verification |
|---|---|
| Border Radii | 11 values including square and circular |
| Colors | 366 entries, including alpha and theme differences |
| Fonts | 27 families, sizes, weights and line heights |
| Shadows | 12 dual-layer neutral and brand shadows |
| Spacing | 22 horizontal and vertical values |
| Stroke Widths | Four logical widths, checked separately against physical pixel alignment |
| Typography | 17 combinations of font tokens, counted separately from primitive values |
| Motion | 17 duration and easing entries |
| Theme Designer | Brand, hue, vibrancy, light and dark overrides, contrast, reset and export |

## Scoped themes

Use semantic roles from tokens/scoped.slint for controls. Check web light and dark, Teams variants, high contrast and custom overrides. Check text measurement, glyph fallback, wrapping, focus, disabled colors, shadow clipping and stroke alignment independently. See [language and fonts](locale.md).

## Nested FluentProvider

Place regional theme, language, font and direction overrides on RFluentProvider. Preserve explicit child bindings. For templates, edit the .slint.in source and regenerate the output. Keep imports relative to the source. Verify that local wrappers forward context across file boundaries, including menus and other detached content.

```powershell
node tools/provider.cjs gallery/only-provider.slint.in
node tools/provider.cjs gallery/only-provider.slint.in --check
node reference/provider.cjs
node reference/theme.cjs --check
pwsh -NoProfile -File verify/provider.ps1
```

The [component inventory](../catalog/coverage.md) identifies implementation entry points. The [detailed test record](15-theme.zh-CN.md) retains historical measurements and known exceptions.
