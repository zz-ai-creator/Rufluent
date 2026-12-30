# TagPicker sizes and appearances

Set `size` and `appearance` on `RTagPicker`. The control, chosen tags, editor
and expand icon take their presentation from the same picker. The defaults
are `medium` and `outline`. Choose `underline`, `filled-lighter` or
`filled-darker` for the other appearances. The darker filled control uses
outlined tags.

| Picker size | Input minimum height | Chosen tag size | Gap | Expand icon |
| --- | ---: | --- | ---: | ---: |
| `medium` | 32px | extra-small | 4px | 16px |
| `large` | 40px | small | 6px | 20px |
| `extra-large` | 44px | medium | 8px | 24px |

The input heights exclude the control border. The control can grow when tags
wrap or when the button placeholder spans multiple lines. Use
`RTagPickerInput` for text entry or `RTagPickerButton` for a selection-only
control. Keep the editor's accessible name independent of the placeholder.
The [sample](../examples/tag-picker/src/PickerSample.rv) receives a controlled
selection. The [variants page](../examples/tag-picker/src/Variants.rv) switches
all twelve controls between two selected people and an empty selection.

## Compare with React

With the repository's reference dependencies installed, run
`node tag-picker-variants.cjs` from `tools/reference`. It uses headless Chrome
with Fluent UI React 9.75.0. Use the printed directory as `$REFERENCE`.
From the repository root run the following with the native CLI and Ruvis path.

```powershell
python -B tools/tag_picker_variants.py "$CLI" "$RENDERER" "$REFERENCE"
```

Append `--recheck "$CAPTURE"` to rescore all four profiles from the original
capture directory. This path reuses the native trace and images. It cannot
establish how a changed renderer behaves.

Each light and dark profile at 1× and 2× includes nine states. They cover
empty and populated inputs, minimized and visible buttons, hover on outline
and filled controls, focus styling and restoration to input mode.
The focus steps use programmatic focus. Each React state requires five
identical frames. Compare all 432 control regions, with a four CSS pixel
margin. Allow at most one CSS pixel of edge error, one channel level at
the flat probes, and at most 1% of pixels with a channel error above eight
in each region. Check the three font metrics on both visible editor modes.
Use the existing `tools/tag_picker.py` scenarios for option selection,
dismissal and input events.
