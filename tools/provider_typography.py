"""Check Provider font scope across live preset changes against the portable Chrome width."""
import argparse
import json
from pathlib import Path

from PIL import Image

from helper_controls import shot_trees
from portable_native import BASE, check_mode, stage_font, validate
from visual_matrix import VisualMatrix


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cli", type=Path)
    args = parser.parse_args()
    validate(BASE)
    stage_font()
    Path("target/rust").mkdir(parents=True, exist_ok=True)
    matrix = VisualMatrix("themes", [str(args.cli), "git", str(BASE)], prefix="provider-font")
    scenarios = {}
    for scale in (1, 2):
        key = f"scale-{scale}"
        steps = scenarios[key] = []
        for state in ("light", "dark", "restored"):
            if state != "light":
                steps.append({"click": "Change"})
            steps.extend([{"advanceMs": 600}, {"tree": True},
                          {"screenshot": (matrix.root / f"{key}-{state}.png").as_posix()}])
        matrix.add(key, "light", scale, steps, motion="reduce")
    results = matrix.run(source="examples/themes/src/ProviderTypography.rv", dynamic_view=True)
    observations = json.loads((BASE / "observed.json").read_bytes())["observations"]
    report = {}
    for key, result in results.items():
        check_mode(result, "rvui")
        scale = int(key[-1])
        controls = observations[f"light-{scale}"]["rest"]["controls"]
        expected, = [c["textWidth"] for c in controls if c["text"] == "Project"]
        for name, tree in shot_trees(scenarios[key], result["steps"]).items():
            spans = [n["layoutBounds"] for n in tree if n["type"] == "span" and n["label"] == "Project"]
            spans.sort(key=lambda b: b["y"])
            widths = [b["width"] for b in spans]
            with Image.open(matrix.root / name) as image:
                rgb = image.convert("RGB")
                colors = [rgb.getpixel((220 * scale, round((b["y"] + 8) * scale))) for b in spans]
                # Each row must still contain the custom foreground, including the local font override.
                ink = []
                for b in spans:
                    y = round(b["y"] * scale)
                    row = rgb.crop((0, y, rgb.width, y + round(b["height"] * scale)))
                    ink.append(sum(count for count, color in row.getcolors(row.width * row.height)
                                   if color == (20, 125, 100)))
            base = (41, 41, 41) if "-dark." in name else (255, 255, 255)
            report[name] = dict(widths=widths, backgrounds=colors, brandPixels=ink)
            if (len(widths) != 5 or not all(ink) or widths[2] <= 0 or widths[2] == expected or widths[:2] + widths[3:] != [expected] * 4
                    or colors != [base, base, (219, 237, 250), base, (41, 41, 41)]):
                raise ValueError(f"{name}: {report[name]}")
    if len(report) != 6:
        raise ValueError("Incomplete theme change matrix")
    (matrix.out / "report.json").write_text(json.dumps(report, indent=2))
    print(len(report), "frames passed")


if __name__ == "__main__":
    main()
