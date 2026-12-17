"""Compare native Field pixels against both Chrome rasterizers without changing RGB gates."""
import csv
import json
from pathlib import Path

from PIL import Image, ImageChops, ImageStat


def compare(suite, expected):
    directory = Path(__file__).resolve().parents[1] / ".local" / suite
    gray = directory / "grayscale"
    tests, alternate = [json.loads((root / "tests.json").read_text(encoding="utf-8"))
                        for root in (directory, gray)]
    assert tests == alternate, f"{suite}: Chrome layout changed"
    rows = []
    for case in tests:
        i = case["id"]
        native = Image.open(directory / f"native-{i}.png").convert("RGB")
        diffs = []
        for root in (directory, gray):
            chrome = Image.open(root / f"{i}.png").convert("RGB")
            assert chrome.size == native.size
            diffs.append(ImageChops.difference(chrome, native))
        for slot, x, y, w, h in case["boxes"] + [["window", 0, 0, *native.size]]:
            rect = tuple(map(round, (x, y, x + w, y + h)))
            errors = [sum(ImageStat.Stat(diff.crop(rect)).mean) / 3 for diff in diffs]
            rows.append([i, slot, x, y, *errors])
    assert len(rows) == expected
    with (directory / "rendering.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["case", "slot", "x", "y", "default_mae", "no_lcd_mae"])
        writer.writerows(rows)
    failed = [row for row in rows if row[-2] >= 10]
    print(suite, len(rows), "RGB failures", len(failed), "no-LCD failures",
          sum(row[-1] >= 10 for row in rows), "max no-LCD in failed regions",
          max((row[-1] for row in failed), default=None), "slots", sorted({r[1] for r in failed}))


compare("field-themes", 1530)
compare("field-controls", 747)
