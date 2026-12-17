"""Rescore saved Chrome and native captures for all button sizes and scales."""
import argparse
import csv
import subprocess
import sys
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--profile", choices=("text-lcd", "text-control"), default="text-lcd")
profile = parser.parse_args().profile
scorer = Path(__file__).with_name("button-press.py")
root = scorer.resolve().parents[1] / ".local" / profile
root.mkdir(parents=True, exist_ok=True)
report = root / "button-press-matrix.csv"
failures = []
with report.open("w", encoding="utf8", newline="") as file:
    writer = csv.writer(file)
    writer.writerow(["size", "dpi", "result", "frames", "regions", "max_button_mae",
                     "max_corner_mae", "max_surface_channel_error", "max_profile_channel_error"])
    for size in ("small", "medium", "large"):
        for dpi in (100, 125, 150):
            folder = "button-press" + (f"-{dpi}" if dpi != 100 else "") + (f"-{size}" if size != "medium" else "")
            print(folder, flush=True)
            result = subprocess.run([sys.executable, "-I", str(scorer), profile, size, str(dpi)])
            if result.returncode:
                failures.append(folder)
                writer.writerow([size, dpi, "failed"])
                continue
            with (root / folder / "pixels.csv").open(encoding="utf8") as source:
                regions = list(csv.DictReader(source))
            with (root / folder / "stroke-profiles.csv").open(encoding="utf8") as source:
                profiles = list(csv.DictReader(source))
            frames = {(r["scheme"], r["step"]) for r in regions}
            assert len(frames) == 450 and len(regions) == 2250
            assert len(profiles) == 2 * len(frames) * round(4 * dpi / 100)
            writer.writerow([
                size, dpi, "passed", len(frames), len(regions),
                max(float(r["mae"]) for r in regions if r["region"] == "button"),
                max(float(r["mae"]) for r in regions if r["region"] == "corner"),
                max(int(r["maximum"]) for r in regions if r["region"] in ("top", "bottom", "fill")),
                max(int(r["maximum"]) for r in profiles),
            ])
print(report)
if failures:
    raise SystemExit("Failed or incomplete captures for " + ", ".join(failures))
