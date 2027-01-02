"""Inventory all exports and exercise example windows complementing Gallery's template references."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import re
import tempfile
import tomllib

from PIL import Image, ImageChops

from visual_matrix import VisualMatrix


def plan(*, standalone=False):
    kit = Path("crates/rufluent")
    exports = tomllib.loads((kit / "Cargo.toml").read_text())["package"]["metadata"]["ruvue"]["components"]
    uses = json.loads(Path("docs/catalog.json").read_bytes())["templateReferences"]
    if set(uses) != set(exports):
        raise ValueError("Component inventory differs from catalog")
    inventory = {}
    for name, source in exports.items():
        path = kit / source
        text = path.read_text(encoding="utf8")
        for css in re.findall(r'<style[^>]*src="([^"]+)"', text):
            text += (path.parent / css).read_text(encoding="utf8")
        families = re.findall(r'(?<![-\w])font-family:\s*([^;}]+)', text)
        if any(f.strip() != "inherit" and "var(--fontFamily" not in f for f in families):
            raise ValueError(f"Fixed font family in {source}")
        inventory[name] = dict(source=source, families=families, gallery=uses[name]["gallery"])
    windows = {}
    for file in sorted(Path("examples").glob("*/src/*.rv")):
        text = file.read_text(encoding="utf8")
        if not re.search(r"<template\s+[^>]*\btitle=", text):
            continue
        package = file.parent
        pending = [file]
        seen = set()
        while pending:
            node = pending.pop()
            if node in seen:
                continue
            seen.add(node)
            markup = re.split(r"<(?:script|style)\b", node.read_text(encoding="utf8"), maxsplit=1)[0]
            markup = re.sub(r"<!--.*?-->", "", markup, flags=re.S)
            for tag in re.findall(r'<([A-Z]\w*)\b', markup):
                local = package / (tag + ".rv")
                if tag not in exports and local.exists():
                    pending.append(local)
        windows[file] = {name for name, usage in uses.items()
                         if any(p.as_posix() in usage["examples"] for p in seen)}
    left = {name for name, info in inventory.items() if standalone or not info["gallery"]}
    jobs = {}
    while left:
        path = max(windows, key=lambda f: len(windows[f] & left))
        if not windows[path] & left:
            raise ValueError(sorted(left))
        jobs[path.as_posix()] = sorted(windows[path])
        left -= windows[path]
    return inventory, jobs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cli", type=Path)
    parser.add_argument("--standalone", action="store_true", help="Cover every export independently of Gallery")
    args = parser.parse_args()
    inventory, jobs = plan(standalone=args.standalone)
    Path("target/rust").mkdir(parents=True, exist_ok=True)
    out = Path(tempfile.mkdtemp(dir="target/rust", prefix="provider-coverage-")).resolve()
    print(out, flush=True)
    (out / "inventory.json").write_text(json.dumps(dict(exports=inventory, jobs=jobs), indent=2))

    def run(source):
        package = Path(source).parts[1]
        m = VisualMatrix(package, [str(args.cli), "git", "."], prefix="scope-" + package)
        for theme in ("light", "dark"):
            m.add(theme, theme, 1, [{"advanceMs": 600}, {"tree": True},
                                   {"screenshot": (m.root / (theme + ".png")).as_posix()}], motion="reduce")
        try:
            results = m.run(source=source, dynamic_view=True)
            frames = []
            for theme, result in results.items():
                if result["diagnostics"] or not result["steps"][1]["elements"]:
                    raise ValueError("Unexpected diagnostics or empty tree")
                with Image.open(m.root / (theme + ".png")) as image:
                    frames.append(image.convert("RGB"))
            diff = ImageChops.difference(*frames)
            r, g, b = diff.split()
            peak = ImageChops.lighter(ImageChops.lighter(r, g), b)
            return dict(root=str(m.root), changed=diff.getbbox() is not None,
                        pixels=diff.width * diff.height, over8=sum(peak.histogram()[9:]))
        except (RuntimeError, ValueError) as exc:
            return dict(root=str(m.root), error=str(exc))

    report = {}
    with ThreadPoolExecutor(max_workers=2) as pool:
        for source, row in zip(jobs, pool.map(run, jobs)):
            report[source] = row
            print(source, row, flush=True)
            (out / "results.json").write_text(json.dumps(report, indent=2))
    return int(any("error" in row for row in report.values()))


if __name__ == "__main__":
    raise SystemExit(main())
