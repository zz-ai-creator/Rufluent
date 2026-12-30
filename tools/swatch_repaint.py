"""Diagnose paint history separately from the normal SwatchPicker gate."""
import argparse
import json
from pathlib import Path

from avatar_cold import compare, frame


def measure(reference, native, probe, key):
    def states(folder):
        return json.loads((folder / f"{key}.json").read_bytes())["states"]

    actual = states(probe)
    index = len(actual) - 1
    item = actual[index]
    recorded = states(reference)[index]
    if any(item[k] != recorded[k] for k in ("boxes", "action", "history")):
        raise ValueError(f"Different state at {key} frame {index}")
    name = "Blue large" if index == 17 else "Mint large"
    box, = (b for b in item["boxes"] if b["name"] == name)
    x, y = box["x"], box["y"]
    scale = int(key[-1])
    bounds = tuple(round(scale * v) for v in (x, y, x + box["width"], y + box["height"]))

    def crop(folder, suffix, hashes=None):
        return frame(folder / f"{key}-{suffix}.png", hashes).crop(bounds)

    before = crop(probe, index, item["hashes"])
    baseline = crop(reference, index, recorded["hashes"])
    covered = crop(probe, "cover", item["cover"])
    repainted = crop(probe, "repaint", item["repaint"])
    rust = crop(native, index)
    return index, dict(name=name, baseline=compare(before, baseline),
                       cover=compare(before, covered), before=compare(before, rust),
                       repaint=compare(repainted, rust))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("native", type=Path)
    parser.add_argument("probes", type=Path, nargs="+")
    parser.add_argument("--isolate", action="store_true",
                        help="Compare independent frame 4 repaint triggers")
    args = parser.parse_args()
    kinds = {"fill", "radius", "outline", "layer", "self", "neighbor", "remote", "history"}
    if len(args.probes) != (len(kinds) if args.isolate else 5):
        parser.error("Expected eight isolated probes or five normal frame probes")
    results = {}
    for key in ("light-1", "light-2", "dark-1", "dark-2"):
        results[key] = {}
        for probe in args.probes:
            index, data = measure(args.reference, args.native, probe, key)
            item = json.loads((probe / f"{key}.json").read_bytes())["states"][index]
            kind = item.get("repaintKind", "both")
            if args.isolate:
                if index != 4 or data["baseline"]["over8"] or data["cover"]["over8"]:
                    parser.error(f"Control mismatch for {key} in {probe}")
                results[key][kind] = data
            elif kind == "both":
                results[key][index] = data
        if set(results[key]) != (kinds if args.isolate else {4, 5, 6, 10, 17}):
            parser.error(f"Unexpected repaint frames in {key}")
    print(json.dumps(results, indent=2, sort_keys=True))
