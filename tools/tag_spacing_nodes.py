"""Pair the original Fluent Tag reference with matching adjacent text nodes.

Keep tag_spacing.py and its single-text-node example as a separate comparison.
"""
from hashlib import sha256
from pathlib import Path

from spacing_matrix import verify
from tag_spacing import NAMES, parts


def adjacent_titles(template, jsx):
    # React renders {m} and the following literal as separate text nodes.
    # Use the HTML separator emitted by React SSR without adding an inline box.
    separator = b"<!-- -->"
    if separator in template or b"const m='MSX'[i]" not in jsx:
        raise ValueError("Unexpected title structure")
    result = template
    for suffix in (b" Plain", b" Clear", b" Icon", b" Media", b" Open", b" Split"):
        if jsx.count(b">{m}" + suffix + b"<") != 1:
            raise ValueError(f"Expected one React title ending in {suffix!r}")
        for size in (b"M", b"S", b"X"):
            title = b">" + size + suffix + b"<"
            if template.count(title) != 1:
                raise ValueError(f"Expected one Rust title {title!r}")
            result = result.replace(title, b">" + size + separator + suffix + b"<")
    if result.count(separator) != 18 or result.replace(separator, b"") != template:
        raise ValueError("Only adjacent node boundaries may change")
    return result


def fixture():
    example = Path("examples/tags")
    content = adjacent_titles((example / "src/Spacing.rv").read_bytes(),
                              Path("tools/reference/tag_spacing.jsx").read_bytes())
    path = example / "target/tag-spacing-nodes" / sha256(content).hexdigest() / "Spacing.rv"
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_bytes(content)
    if path.read_bytes() != content:
        raise ValueError(f"Fixture content changed at {path}")
    return path.as_posix()


if __name__ == "__main__":
    verify("tags", "tag-spacing-nodes", fixture(), (852, 240), NAMES, parts)
