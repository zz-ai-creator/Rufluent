"""Group direct light-dark() uses in component styles. Reachability is not proof of a defect."""
import argparse
from collections import defaultdict
from functools import cache
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
BLOCK = re.compile(r"<style\b[^>]*>(.*?)</style>", re.S)
SKIP = re.compile(r"""/\*.*?\*/|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'""", re.S)
CALL = re.compile(r"([\w-]*)\(|\)")


def direct_colors(value):
    """Yield spans of color calls outside custom property fallbacks."""
    stack = []
    for part in CALL.finditer(value):
        if part[0] != ")":
            stack.append((part[1].lower(), part.start()))
        else:
            name, pos = stack.pop()
            if name == "light-dark" and not any(parent == "var" for parent, _ in stack):
                yield pos, part.end()
    if stack:
        raise ValueError(f"Unclosed CSS function in {value!r}")


def category(prop, selector):
    if prop in ("box-shadow", "--key", "--ambient") and "focus" not in selector:
        return "shadow"
    if "focus" in selector or prop.startswith("outline"):
        return "focus"
    if prop in ("color", "--caption", "--symbol", "--detail"):
        return "foreground"
    if prop.startswith("background") or prop == "--fill":
        return "surface"
    if prop.startswith("border") or prop == "--ring":
        return "border"
    return "other"


def candidates(text, inline):
    blocks = BLOCK.finditer(text) if inline else [re.match(r"(.*)", text, re.S)]
    for block in blocks:
        # Blank strings and comments without shifting the offsets of declarations.
        css = SKIP.sub(lambda m: " " * len(m[0]), block[1])
        for rule in re.finditer(r"([^{}]+)\{([^{}]*)\}", css):
            selector = block[1][rule.start(1):rule.end(1)].strip()
            for decl in re.finditer(r"(?:^|;)\s*([\w-]+)\s*:\s*([^;]+)", rule[2]):
                prop = decl[1]
                offset = block.start(1) + rule.start(2) + decl.start(2)
                for start, end in direct_colors(decl[2]):
                    yield dict(group=category(prop, rule[1]), selector=selector, property=prop,
                               line=text.count("\n", 0, offset + start) + 1,
                               value=text[offset + start:offset + end])


def scan(root):
    components = json.loads((root / "docs/contracts.json").read_bytes())["components"]
    paths = {name: root / item["source"] for name, item in components.items()}

    @cache
    def dependencies(path):
        src = re.sub(r"<!--.*?-->", "", path.read_text(encoding="utf-8-sig"), flags=re.S)
        if path.suffix == ".css":
            return {path.parent / s for s in re.findall(r"""@import\s+["']([^"']+)""", src)}
        tags = set(re.findall(r"<(R[A-Z]\w*)\b", src))
        sheets = re.findall(r"""<style\b[^>]*?\bsrc\s*=\s*["']([^"']+)""", src)
        return {paths[key] for key in tags & paths.keys()} | {path.parent / s for s in sheets}

    users = defaultdict(set)
    for name, source in paths.items():
        pending = [source]
        while pending:
            path = pending.pop().resolve()
            if name not in users[path]:
                users[path].add(name)
                pending.extend(dependencies(path))
    for path, names in sorted(users.items()):
        raw = path.read_bytes()
        for row in candidates(raw.decode("utf-8-sig"), path.suffix == ".rv"):
            yield dict(row, file=path.relative_to(root).as_posix(), entries=sorted(names),
                       sha256=hashlib.sha256(raw).hexdigest())


def batches(rows, provider):
    """Rank common color pairs within a role. Only React defines which token applies."""
    tokens = defaultdict(list)
    themes = {}
    for name in ("webLight", "webDark"):
        block = re.search(r':where\(\.provider\[data-theme="' + name + r'"\]\)\s*\{([^{}]*)\}', provider)
        if not block:
            raise ValueError(f"Missing provider theme {name}")
        themes[name] = dict(re.findall(r"--(color\w+):\s*(#[0-9A-Fa-f]{6})\s*;", block[1]))
    for name, light in themes["webLight"].items():
        dark = themes["webDark"].get(name)
        if dark:
            tokens[f"light-dark({light},{dark})".lower()].append(name)

    grouped = defaultdict(list)
    for row in rows:
        # Don't conflate semantically different uses of the same color.
        value = re.sub(r"\s+", "", row["value"]).lower()
        grouped[row["group"], value].append(row)
    result = []
    for (role, value), uses in grouped.items():
        entries = sorted({name for row in uses for name in row["entries"]})
        files = {row["file"] for row in uses}
        result.append(dict(group=role, value=value, tokenCandidates=sorted(tokens[value]),
                           entries=entries, files=len(files), uses=uses))
    return sorted(result, key=lambda item: (-len(item["entries"]), -item["files"],
                                             -len(item["uses"]), item["group"], item["value"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--json", action="store_true", help="Include source lines, file hashes and reachable entries")
    mode.add_argument("--batches", action="store_true",
                      help="Rank roles and light/dark pairs by unique reach, with possible web theme tokens (JSON)")
    args = parser.parse_args()
    rows = list(scan(ROOT))
    if args.batches:
        provider = (ROOT / "crates/rufluent/src/provider.css").read_text(encoding="utf-8")
        print(json.dumps(batches(rows, provider), indent=2, ensure_ascii=False))
    elif args.json:
        print(json.dumps(rows, indent=2, ensure_ascii=False))
    else:
        for group in sorted({row["group"] for row in rows}):
            matches = [row for row in rows if row["group"] == group]
            print(group, len(matches), "uses in", len({m["file"] for m in matches}), "files,",
                  len({entry for m in matches for entry in m["entries"]}), "reachable entries")
