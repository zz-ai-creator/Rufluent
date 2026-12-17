"""Bind each capture to its sources and artifacts without recording host paths."""
import hashlib
import json
from pathlib import Path

THEMES = ("light", "dark")
CONTROLS = ("button", "input", "select")
PAIRS = ("rest", "disabled", *(f"{tag}-{state}" for tag in CONTROLS
                              for state in ("focus", "hover", "press")))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sources(side):
    if side == "native":
        paths = [Path("tools/native.py"), *Path("apps/fixtures").glob("*.ruvue"),
                 Path("tools/preview.py"),Path("crates/rufluent/icons/RChevronDown.ruvue"),*Path("crates/rufluent/components").glob("*.ruvue")]
    elif side == "react":
        paths = [Path("tools/reference") / name for name in
                 ("package.json", "package-lock.json", "app.jsx", "capture.cjs", "stable.cjs")]
    else:
        raise ValueError(side)
    return {p.as_posix(): digest(p) for p in sorted(paths)}


def artifacts(side):
    for theme in THEMES:
        for state in PAIRS:
            yield f"{theme}-{side}-{state}.png"
        if side == "react":
            yield f"{theme}-react.json"
        else:
            yield f"{theme}-trace.json"
            for case in ("tree", "focus", *CONTROLS, "selection", "disabled", "edit"):
                yield f"{theme}-{case}-result.json"


def verify(root, scale, side):
    path = root / f"{side}-capture.json"
    if not path.exists():
        raise ValueError(f"Missing completed {side} capture at {scale}x")
    record = json.loads(path.read_text(encoding="utf8"))
    if record["scale"] != scale or record["sources"] != sources(side):
        raise ValueError(f"Stale {side} capture at {scale}x")
    for name in artifacts(side):
        if record["files"].get(name) != digest(root / name):
            raise ValueError(f"Changed capture artifact: {name}")
    return record["sources"]
