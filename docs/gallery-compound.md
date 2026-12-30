# Gallery compound button checks

The reference covers the two CompoundButtons in the Gallery counter card.
It includes the neighboring menu trigger in the flex row. Only the two
CompoundButtons are scored here. For standalone direction, wrapping and
interaction coverage see [the parity checks](parity.md#compound-button-direction-and-wrapping).

## Capture once

From `tools/reference` run `node gallery-compound.cjs` with the existing
offline dependencies and Chrome. Keep the printed folder. It contains one
reference per theme and device scale, with five identical frames for each.
The provider uses the card background and the row has the width available
inside the rail, content padding and card at an 880 CSS pixel viewport.

Reuse a matching four-profile Gallery capture if one is available. A fresh
capture from the repository root uses the existing CLI and Ruvis crate.

~~~powershell
python -B tools/gallery.py $CLI $RUVIS --matrix --regions
~~~

The command generates one matrix. Its wall time includes preparation,
host build checks and scripted replay. It does not measure desktop startup.

## Recheck a batch offline

Pass one or more original Gallery output folders followed by the browser
reference folder. Keep the original paths because the scenario files contain
absolute screenshot paths. Supply the folder containing `matrix.trace.json`.

~~~powershell
python -B tools/gallery_compound.py $GALLERY $REFERENCE
python -B tools/gallery_compound.py $PREVIOUS $GALLERY $REFERENCE
~~~

Each matrix must have four successful Rust cases and the expected tree
immediately before the buttons screenshot. The check uses one common origin
for the whole row. It compares row dimensions, button boxes, icon, text
container, title line and secondary line within one CSS pixel. Absolute page
position belongs to the separate Gallery comparison. Each button region
includes four CSS pixels on all sides. A flat probe may differ by at most one
channel level. At most 1% of the pixels in a region may differ by more than
eight channel levels. Pinned screenshots and names, visibility and disabled
state are required. The tree supplies line boxes. It does not supply computed
font properties, which are inspected in the standalone example.

The command prints JSON indexed by capture folder. A nonempty issues list
fails the comparison. Missing or inconsistent inputs abort verification.
Archived results describe the original build only. This command never starts
a native host, a browser or Cargo.
The exit codes are 0 for success, 1 for measured differences and 2 for invalid inputs.
