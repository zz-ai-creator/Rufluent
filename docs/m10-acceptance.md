# RButton, RInput and RSelect acceptance

[简体中文](m10-acceptance.zh-CN.md) · [Reproduction guide](m10.md)

The reference uses Fluent UI React 9.75.0 and Chrome 159.0.8154.59. The [1×](../catalog/pilot.json) and [2×](../catalog/pilot-2x.json) reports compare 44 light and dark state pairs. All 12 resting boxes have zero edge error. All 396 top, fill and bottom samples match exactly. Geometry, spacing and baseline tolerance is one logical pixel.

| Check | Observations |
|---|---|
| Button | Keyboard focus covers two logical pixels on each side. The [generic outline probe](../catalog/css-paint.json) records platform colors separately from [explicit CSS](../catalog/css-border.json). |
| Input | Tab selects Alex. Selection backgrounds match #3367D1 in light and #083CA6 in dark. [Eight editor cases](../catalog/editor.json) include read-only and invalid fields. |
| Select | Both focus and press match along every straight border and both rows of the focus line at logical scale. [Six popup cases](../catalog/popup.json) cover dismissal, pending value, repeated activation, commit and layout. |
| Text | [32 field measurements](../catalog/field-ink.json) and [eight locale checks](../catalog/locales.json) cover placement, including RTL. |

QuickJS and V8 each passed six component contracts. All 21 checks across ten keyboard paths, 12 Select key paths, six forward and reverse Tab paths and 30 high contrast checks passed.

## Pixel accounting

At 1× the browser blends the focus stroke at (15, 142) just outside the rounded corner on both focus and press. The native pixel stays at its resting background. The RGB intervals for half a quantization step intersect at 11.90–12.29% coverage in light and 12.01–12.39% in dark. The reports retain both RGB triples and the interval. There is no such pixel at 2×. [Classification](../tools/regions.py) requires a one-physical-pixel neighbor, a shared stroke and a compatible partial blend in every channel. Unexplained outside pixels fail. The anchored popup is counted separately because Chrome's system menu is absent from page screenshots. Text, icon and corner raster differences remain in the totals.

## Reference stability

After fonts and finite animations settle, the browser waits two animation frames between samples. Five consecutive PNG hashes must agree for each of 68 references, including changed values and [fixed high contrast](../catalog/contrast.json). A mismatch preserves all frames by hash and stops comparison. The [initial sample](../catalog/contrast-initial.json) includes #2CA92C on part of the 2× disabled Select stroke. Stable samples match #2CAA2C at both scales. The negative test changes only the third frame.

Follow the reproduction guide first. Set RUVUE to the CLI executable and RUVIS to the renderer source directory. Optional `RUFLUENT_REUSE_PREVIEW=1` reuses a verified executable in a fresh process per scenario.

```sh
(cd tools/reference && node test-stable.cjs && node contrast.cjs && node editor.cjs && node popup.cjs)
python tools/contrast.py "$RUVUE" "$RUVIS"
python tools/editor.py "$RUVUE" "$RUVIS"
python tools/popup.py "$RUVUE" "$RUVIS"
python tools/contracts.py "$RUVUE" "$RUVIS" quickjs
python tools/contracts.py "$RUVUE" "$RUVIS" v8
python tools/test_regions.py
python tools/audit.py --require-parity
```

These checks cover selected states and two fixed options. Desktop IME, screen readers, OS forced colors, arbitrary option models and exact system menu rendering need separate validation.
