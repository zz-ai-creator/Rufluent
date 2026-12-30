"""Diagnose partial repaint on an unchanged circular swatch at device scale one."""
import argparse
import json
from math import ceil
from pathlib import Path

from avatar_cold import frame, compare, rect


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("probe", type=Path)
    args = parser.parse_args()
    probe = json.loads((args.probe / "rows.json").read_bytes())
    results = {}
    for theme in ("light", "dark"):
        original = json.loads((args.reference / f"{theme}-1.json").read_bytes())
        if original["version"] != probe["version"] or original["browser"] != probe["browser"]:
            raise ValueError("Browser or component version changed")
        control = json.loads((args.probe / f"{theme}.json").read_bytes())
        x, y, w, h = rect(control["box"])
        box = (x, y, x + w, y + h)
        plain = frame(args.probe / control["file"], control["hashes"]).crop(box)
        if not control["border"].startswith("0px"):
            raise ValueError("Missing borderless control")
        rows = [r for r in probe["rows"] if r["theme"] == theme]
        if [r["dx"] for r in rows] != [-60, -20, -8, -4, 0, 4, 8, 12, 16, 20, 24, 32]:
            raise ValueError("Incomplete shift sweep")
        results[theme] = []
        for row in rows:
            first, last = row["frames"]
            if any(first[k] != last[k] for k in ("markup", "box", "backgroundColor", "border",
                                                 "borderRadius", "focus")):
                raise ValueError("Swatch changed between captures")
            if any(control[k] != last[k] for k in ("box", "backgroundColor", "borderRadius")):
                raise ValueError("Control geometry or color changed")
            images = []
            for index, f in enumerate((first, last), 3):
                state = original["states"][index]
                if f["log"] != state["history"] or f["focus"] != "Blue extra-small":
                    raise ValueError("Interaction mismatch")
                tile = frame(args.probe / f["file"], f["hashes"]).crop(box)
                if row["dx"] == 0:
                    expected = frame(args.reference / f"{theme}-1-{index}.png", state["hashes"])
                    if compare(tile, expected.crop(box))["over8"]:
                        raise ValueError("Zero shift differs from reference")
                images.append(tile)
            before, after = images
            end = ceil(last["right"])
            prediction = before.copy()
            if x < end < x + w:
                prediction.paste(plain.crop((0, 0, end - x, h)), (0, 0))
            results[theme].append(dict(dx=row["dx"], end=end, change=compare(before, after),
                                       error=compare(prediction, after)))
        print(theme, len(rows), sum(r["change"]["over8"] > 0 for r in results[theme]),
              max(r["error"]["peak"] for r in results[theme]))
    (args.probe / "analysis.json").write_text(json.dumps(results, indent=2), encoding="utf8")


if __name__ == "__main__":
    main()
