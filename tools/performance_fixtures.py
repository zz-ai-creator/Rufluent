"""Generate isolated paint diagnostics without modifying the measured application."""
from pathlib import Path
import hashlib
import json
import re
import sys

ROOT = Path("target/performance")
APP = Path("examples/performance/App.ruvue")
COMPONENTS = Path("crates/rufluent/components")
FILES = [APP, *(COMPONENTS / ("R"+name+".ruvue") for name in ("Theme", "Input", "FieldSurface", "Button"))]
VARIANTS = ("baseline", "control", "no-fill", "no-border", "square", "clip", "no-ink", "no-text")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def button(source, variant):
    # The workload uses secondary enabled buttons. Keep all geometry and event handlers.
    if variant == "baseline":
        flex = re.findall(r"^(\.[\w-]+) \{ display: flex;", source, re.M)
        source = source.replace("{ display: flex;", "{")
        # Remove only the optional theme defaults introduced after the frozen workload.
        source = re.sub(r"var\((--[\w-]+), light-dark\(#[\da-f]+, #[\da-f]+\)\)", r"var(\1)", source)
        data = source.replace(".action { max-width: 100%; color: var(--ink, #242424);", ".action { max-width: 100%;").encode()
        # Authenticate the original Git blob before emitting its lowercase markup.
        original = data.replace(b"<text ", b"<Text ").replace(b"</text>", b"</Text>")
        blob = b"blob %d" % len(original) + bytes([0]) + original
        if hashlib.sha1(blob).hexdigest() != "da27c918f50ce3b044f9ebbc8c72009c3a52b506":
            raise ValueError("Different Button from 6a2fd2c")
        migrated = data.decode()
        for selector in flex:
            migrated = migrated.replace(selector + " {", selector + " { display: flex;")
        return migrated
    lines = []
    for line in source.splitlines(keepends=True):
        if line.startswith((".action {", ".action:hover {", ".action:active {")):
            if variant == "no-fill":
                line = re.sub(r"background: [^;]+;", "background: transparent;", line)
            elif variant == "no-border":
                line = re.sub(r"border-color: [^;]+;", "border-color: transparent;", line)
                line = line.replace("border: 1px solid #d1d1d1", "border: 1px solid transparent")
            elif variant == "square":
                line = line.replace("border-radius: 4px", "border-radius: 0px")
            elif variant == "clip" and line.startswith(".action {"):
                line = line.replace(".action {", ".action { overflow: hidden;")
        if variant == "no-ink" and line.startswith(".label {"):
            line = line.replace(".label {", ".label { color: transparent;")
        if variant == "no-text":
            line = line.replace('<text class="label">{{ label }}</text>', '<text class="label">{{ "" }}</text>')
        lines.append(line)
    result = "".join(lines)
    if variant != "control" and result == source:
        raise ValueError("Unapplied diagnostic: " + variant)
    return result


def generate(check=False):
    sources = {p.name: p.read_bytes() for p in FILES}
    manifest = {"sources": {str(p.as_posix()): sha(sources[p.name]) for p in FILES}, "variants": {}}
    app = sources["App.ruvue"].decode().replace(
        "import { RTheme, RInput, RButton } from 'rufluent'",
        "\n".join(f"import {n} from './{n}.ruvue'" for n in ("RTheme","RInput","RButton")))
    if not check:
        consumer = ROOT / "app"
        (consumer / "src").mkdir(parents=True, exist_ok=True)
        (consumer / "App.ruvue").write_bytes(sources["App.ruvue"])
        (consumer / "src/lib.rs").write_bytes((APP.parent/"src/lib.rs").read_bytes())
        (consumer / "Cargo.toml").write_bytes((APP.parent/"Cargo.toml").read_bytes().replace(
            b"../../crates/", b"../../../crates/"))
    if (ROOT/"app/App.ruvue").read_bytes() != sources["App.ruvue"]:
        raise ValueError("Stale performance consumer")
    assert len(re.findall(r'\{ id: "\d+", title: "Row \d+" \}', app)) == 100
    assert "height: 32px" in app and "height: 600px" in app and "overflow-y: auto" in app
    for variant in VARIANTS:
        directory = ROOT / variant
        files = dict(sources)
        files["App.ruvue"] = app.encode()
        files["RButton.ruvue"] = button(sources["RButton.ruvue"].decode(), variant).encode()
        if variant == "control":
            assert files["RButton.ruvue"] == sources["RButton.ruvue"]
        if not check:
            directory.mkdir(parents=True, exist_ok=True)
        for name, data in files.items():
            path = directory / name
            if check:
                if path.read_bytes() != data:
                    raise ValueError(f"Diagnostic source drift: {path}")
            elif not path.exists() or path.read_bytes() != data:
                path.write_bytes(data)
        manifest["variants"][variant] = {name: sha(data) for name, data in files.items()}
    target = ROOT / "manifest.json"
    encoded = (json.dumps(manifest, indent=2) + "\n").encode()
    if check:
        if target.read_bytes() != encoded:
            raise ValueError("Stale diagnostic manifest")
    else:
        target.write_bytes(encoded)
    return manifest


if __name__ == "__main__":
    print(json.dumps(generate("--check" in sys.argv)["sources"], indent=2))
