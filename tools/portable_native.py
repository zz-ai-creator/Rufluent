"""Rust control matrix with the original spacing and pixel gates."""
import json
import argparse
import shutil
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageChops

from gallery_pixels import regions
from helper_controls import shot_trees
from ruvis_pin import check_record
from theme_regions import edges, exact_pixels
from visual_contract import FONT, digest
from portable_visual import BASE, TABLE, TOOLS, validate
from visual_matrix import VisualMatrix

ENTRY = Path("examples/themes/src/PortableControls.rv")
FONT_ASSET = ENTRY.parents[1] / "target/portable-font" / Path(FONT).name


def actions(root, key, case):
    steps = []
    for state in case["states"]:
        for op in state["actions"]:
            if set(op) == {"move"}:
                steps.append({"pointerMove": op["move"]})
            elif set(op) == {"key"}:
                steps.append(op)
            else:
                raise ValueError(f"Unsupported action {op}")
        if state["focus"] >= 0:
            steps.append({"assertFocused": ["Create", "Pin"][state["focus"]]})
        steps.append({"assertSemantics": {"label": "Pin", "role": "Button", "ariaPressed": state["pressed"]}})
        steps.extend([{"advanceMs": 600}, {"tree": True},
                      {"screenshot": (root / f"{key}-{state['id']}.png").as_posix()}])
    return steps


def capture(cli, mode, recheck=None, entry=ENTRY):
    validate(BASE)
    if not recheck:
        stage_font()
        before = font_identity(FONT_ASSET)
    if mode not in ("rvui", "static"):
        raise ValueError(mode)
    Path("target/rust").mkdir(parents=True, exist_ok=True)
    args = [str(cli), "git", str(BASE)]
    if recheck:
        args.extend(["--recheck", str(recheck)])
    matrix = VisualMatrix("themes", args, prefix="portable-" + mode)
    for key, case in TABLE.items():
        matrix.add(key, case["theme"], case["scale"], actions(matrix.root, key, case), motion="reduce")
    results = matrix.run(source=entry.as_posix(), release=mode == "static", dynamic_view=mode == "rvui")
    for case in results.values():
        check_mode(case, mode)
    if not recheck:
        if font_identity(FONT_ASSET) != before:
            raise ValueError("Font asset changed during capture")
        receipt = dict(font=before, trace=digest(matrix.root / "trace.json"),
                       reference=digest(BASE / "manifest.json"))
        (matrix.root / "font.json").write_text(json.dumps(receipt), encoding="utf8")
    validate(BASE)
    return matrix, results


def check_mode(case, mode):
    expected = {"rvui": "rust-view", "static": "static-rust"}[mode]
    if (case["execution"] != expected or case["behavior"] != "rust" or case["requiresVm"]
            or case["engine"] != "native" or case["diagnostics"]):
        raise ValueError(f"Unexpected native execution for {mode}")
    if mode == "rvui" and case.get("viewFormat") != "rvui-binary-v12":
        raise ValueError("Missing binary RVUI v12 evidence")
    if mode == "static" and "viewFormat" in case:
        raise ValueError("Unexpected dynamic view on static host")


def compare(root, key, case, observed, result, out):
    scale = case["scale"]
    steps = result["steps"]
    expected = actions(root, key, case)
    for step, op in zip(steps, expected, strict=True):
        if not step["ok"] or step["action"] != next(iter(op)):
            raise ValueError(f"Failed action {key} {op}")
    trees = shot_trees(expected, steps)
    rows = {}
    issues = []
    for state in case["states"]:
        frame = state["id"]
        name = f"{key}-{frame}.png"
        tree = trees[name]
        controls = observed[frame]["controls"]
        actual = [node for node in tree if node["type"] in ("button", "label")]
        if len(actual) != len(controls):
            raise ValueError(f"Unexpected control count {name}")
        with Image.open(BASE / key / f"{frame}.png") as ref, Image.open(root / name) as native:
            if native.size != ref.size:
                raise ValueError(f"Viewport mismatch {name}")
            channels = ImageChops.difference(ref.convert("RGB"), native.convert("RGB")).split()
            diff = ImageChops.lighter(ImageChops.lighter(*channels[:2]), channels[2])
        zones = [dict(name="viewport", box=[0, 0, case["width"], case["height"]])]
        metrics = rows[frame] = dict(layout={}, exact={}, textWidths={})
        for control in controls:
            text = control["text"]
            node, = [n for n in actual if n["label"] == text]
            if (node["focused"] != control["focused"] or node["disabled"] != control["disabled"]
                    or node.get("ariaPressed") != {"true": True, "false": False, None: None}[control["pressed"]]):
                issues.append([name, text, "state"])
            span, = [n for n in tree if n["type"] == "span" and n["label"] == text]
            metrics["textWidths"][text] = span["layoutBounds"]["width"]
            if metrics["textWidths"][text] != control["textWidth"]:
                issues.append([name, text, "fontAdvance", metrics["textWidths"][text], control["textWidth"]])
            native_edges = edges([node["layoutBounds"][k] for k in ("x", "y", "width", "height")])
            error = max(abs(a-b) for a, b in zip(native_edges, edges(control["box"]), strict=True))
            metrics["layout"][text] = error
            if error > 1:
                issues.append([name, text, "layout", error])
            zones.append(dict(name=text, box=control["box"]))
            sample, failed = exact_pixels(diff, scale, control["box"])
            metrics["exact"][text] = sample
            if failed:
                issues.append([name, text, "pixels", *sample])
        metrics["expanded"] = regions(dict(regions=zones, scale=scale), diff)
        for area in metrics["expanded"]:
            if area["flagged"]:
                issues.append([name, area["name"], "expanded", area["over8"]])
        if any(issue[0] == name for issue in issues):
            diff.save(out / f"{key}-{frame}.diff.png")
    return rows, issues


def evaluate(root, mode, out, entry=ENTRY):
    started = time.monotonic()
    validate(BASE)
    trace = root / "trace.json"
    check_record(root / "ruvis-pin.json", trace)
    receipt = json.loads((root / "capture.json").read_bytes())
    if receipt.get("dynamicView", False) != (mode == "rvui") or receipt.get("release", False) != (mode == "static"):
        raise ValueError("Wrong renderer receipt")
    if receipt["source"] != dict(path=entry.as_posix(), sha256=digest(entry)):
        raise ValueError("Native fixture changed")
    hashes = receipt["hashes"]
    required = {"trace.json", "matrix.json"}
    for key, case in TABLE.items():
        required.add(f"{key}.json")
        required.update(f"{key}-{s['id']}.png" for s in case["states"])
        if json.loads((root / f"{key}.json").read_bytes()) != actions(root, key, case):
            raise ValueError(f"Changed scenario {key}")
    if set(hashes) != required or any(digest(root / f) != hashes[f] for f in required):
        raise ValueError("Incomplete or changed native capture")
    cases = json.loads(trace.read_bytes())["cases"]
    if [c["id"] for c in cases] != list(TABLE):
        raise ValueError("Unexpected case inventory")
    if len({c["result"]["executable"] for c in cases}) != 1:
        raise ValueError("Expected one shared host per renderer")
    obs = json.loads((BASE / "observed.json").read_bytes())["observations"]
    evidence = root / "font.json"
    witness = json.loads(evidence.read_bytes()) if evidence.exists() else {}
    report = dict(mode=mode, reference=digest(BASE / "manifest.json"), cases={}, issues=[],
                  font=witness.get("font"), trace=digest(trace))
    if not report["font"]:
        report["issues"].append(["host", "Inter Variable", "fontUnavailable"])
    elif (report["font"] != font_identity(TOOLS / FONT)
          or witness["reference"] != report["reference"] or witness["trace"] != report["trace"]):
        raise ValueError("Stale font evidence")
    with ThreadPoolExecutor(max_workers=4) as pool:
        tasks = {}
        for c in cases:
            key = c["id"]
            check_mode(c["result"], mode)
            tasks[key] = pool.submit(compare, root, key, TABLE[key], obs[key], c["result"], out)
        for key, task in tasks.items():
            rows, issues = task.result()
            report["cases"][key] = rows
            report["issues"].extend(issues)
    report["seconds"] = time.monotonic() - started
    (out / "comparison.json").write_text(json.dumps(report, indent=2), encoding="utf8")
    return report


def font_identity(path):
    return dict(family="PortableInter", asset=FONT_ASSET.as_posix(), sha256=digest(path))


def stage_font():
    # Ruvue resolves local CSS resources within the example package.
    source = TOOLS / FONT
    FONT_ASSET.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, FONT_ASSET)
    if digest(FONT_ASSET) != digest(source):
        raise ValueError("Bundled font copy mismatch")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cli", type=Path)
    parser.add_argument("--mode", choices=["rvui", "static", "both"], default="both")
    parser.add_argument("--recheck", type=Path)
    parser.add_argument("--keep", action="store_true", help="Retain successful native screenshots for rechecking")
    parser.add_argument("--portal", action="store_true", help="Render the same controls into a separate mount node")
    args = parser.parse_args()
    entry = ENTRY.with_name("PortalControls.rv") if args.portal else ENTRY
    if args.recheck and args.mode == "both":
        parser.error("Select the captured mode for --recheck")
    validate(BASE)
    failed = False
    for mode in (["rvui", "static"] if args.mode == "both" else [args.mode]):
        start = time.monotonic()
        matrix, _ = capture(args.cli, mode, args.recheck, entry)
        report = evaluate(matrix.root, mode, matrix.out, entry)
        print(mode, len(report["issues"]), "issues", round(report["seconds"], 3),
              "comparison seconds", round(time.monotonic() - start, 3), "total seconds")
        failed |= bool(report["issues"])
        if not args.recheck and not args.keep and not report["issues"]:
            for path in matrix.files:
                if path.suffix == ".png":
                    path.unlink()
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
