"""Check explicit and direction-only nested providers in one Rust host."""
import argparse
import json
from pathlib import Path
import tempfile

from PIL import Image, ImageChops

import ruvis_pin
from visual_matrix import digest


def score(path, scale):
    # Fluent UI React 9.75.0 colorNeutralBackground4, independent of provider.css.
    with Image.open(path) as image:
        if image.size != (240 * scale, 180 * scale):
            raise ValueError(f"Unexpected image size {image.size} at {path}")
        image = image.convert("RGBA")
    height = 60 * scale
    results = {}
    for i, (name, gray) in enumerate((("webDark", 10), ("directionOnly", 10), ("webLight", 240))):
        block = image.crop((0, i * height, image.width, (i + 1) * height))
        reference = Image.new("RGBA", block.size, (gray, gray, gray, 255))
        channels = ImageChops.difference(block, reference).split()
        peak = channels[0]
        for channel in channels[1:]:
            peak = ImageChops.lighter(peak, channel)
        results[name] = dict(peak=peak.getextrema()[1], changed=sum(peak.histogram()[1:]))
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cli", type=Path)
    parser.add_argument("renderer", type=Path)
    args = parser.parse_args()
    entry = Path("examples/themes/src/Nested.rv")
    root = Path("target/rust")
    root.mkdir(parents=True, exist_ok=True)
    out = Path(tempfile.mkdtemp(dir=root, prefix="nested-provider-")).resolve()
    print(out, flush=True)
    jobs = []
    for theme in ("light", "dark"):
        for scale in (1, 2):
            key = f"{theme}-{scale}"
            scenario = out / f"{key}.json"
            scenario.write_text(json.dumps([{"tree": True}, {"screenshot": (out / f"{key}.png").as_posix()}]))
            jobs.append(dict(id=key, theme=theme, scale=scale, motion="reduce", scenario=str(scenario)))
    matrix = out / "matrix.json"
    matrix.write_text(json.dumps(jobs, indent=2))
    report = dict(cli=digest(args.cli), source=digest(entry), cases={}, issues=[])
    proc = ruvis_pin.run_matrix(args.cli, args.renderer, "rufluent-themes", matrix,
                                out / "matrix.trace.json", entry.as_posix())
    if proc.returncode:
        return proc.returncode
    for job in jobs:
        key = job["id"]
        path = out / f"{key}.png"
        blocks = score(path, job["scale"])
        report["cases"][key] = dict(sha256=digest(path), blocks=blocks)
        report["issues"].extend([key, name] for name, values in blocks.items() if values["changed"])
    (out / "report.json").write_text(json.dumps(report, indent=2))
    print(report["issues"])
    return int(bool(report["issues"]))


if __name__ == "__main__":
    raise SystemExit(main())
