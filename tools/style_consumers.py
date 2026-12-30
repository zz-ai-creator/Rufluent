"""List Rust workspace consumers of shared component styles before running parity tests."""
import argparse
import json
from pathlib import Path
import re
import tomllib


def impact(root, changes):
    kit = root / "crates/rufluent"
    members = tomllib.loads((root / "Cargo.toml").read_text(encoding="utf8"))["workspace"]["members"]
    library = tomllib.loads((kit / "Cargo.toml").read_text(encoding="utf8"))["package"]
    exports = library["metadata"]["ruvue"]["components"]
    views = {name: (kit / path).resolve(strict=True) for name, path in exports.items()}
    paths = set()
    for change in changes:
        path = (root / change).resolve(strict=True)
        if not path.is_relative_to(kit) or path.suffix not in {".rv", ".css"}:
            raise ValueError(f"Expected a library .rv or .css file: {change}")
        paths.add(path)

    def references(path):
        # Include Rust imports as well as tags, so an aliased import remains visible.
        text = path.read_text(encoding="utf8")
        text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
        tags = set(re.findall(r"<(R[A-Z]\w*)\b", text))
        for item in re.findall(r"^\s*(?:pub\s+)?use\s+[^;]+;", text, flags=re.M):
            tags.update(re.findall(r"\bR[A-Z]\w*\b", item))
        names = tags.intersection(views)
        styles = {(path.parent / rel).resolve() for rel in re.findall(
            r"""<style\b[^>]*?\bsrc\s*=\s*["']([^"']+)["']""", text)}
        return names, styles

    uses = {name: references(path) for name, path in views.items()}
    direct = {name for name, path in views.items() if path in paths or uses[name][1] & paths}
    known = set(views.values()).union(*(styles for _, styles in uses.values()))
    if paths - known:
        raise ValueError(f"No exported component matched: {sorted(paths - known)}")
    affected = direct.copy()
    while parents := {name for name, (refs, _) in uses.items() if refs & affected} - affected:
        affected.update(parents)

    packages = {}
    for folder in members:
        base = root / folder
        if base == kit:
            continue
        matches = {}
        for file in sorted((base / "src").rglob("*.rv")):
            refs, styles = references(file)
            if refs & affected or styles & paths:
                matches[file.relative_to(root).as_posix()] = sorted(refs & affected)
        if matches:
            name = tomllib.loads((base / "Cargo.toml").read_text(encoding="utf8"))["package"]["name"]
            packages[name] = matches
    return dict(direct=sorted(direct), indirect=sorted(affected - direct), packages=packages)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", type=Path, nargs="+", help="Paths from the workspace root")
    print(json.dumps(impact(Path.cwd().resolve(), parser.parse_args().files), indent=2))
