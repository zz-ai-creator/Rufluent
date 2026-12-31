"""Check the manual slot review against the current public documentation and Rust catalog."""
from collections import Counter

from slot_inventory import ROOT, inventory


def review(data, markdown):
    if not markdown.startswith("# Fluent " + data["version"] + " "):
        raise ValueError("Review version differs from the pinned reference")
    remaining = {key: entry for key, entry in data["entries"].items() if entry.get("review")}
    counts = Counter()
    for line in markdown.splitlines():
        if not line.startswith("| R"):
            continue
        name, *groups, note = [v.strip() for v in line.strip("|").split("|")]
        if len(groups) != 5 or not note or name not in remaining:
            raise ValueError(f"Unknown, duplicate or incomplete component: {name}")
        entry = remaining.pop(name)
        fields = [g.split() if g != "-" else [] for g in groups]
        if sorted(f for group in fields for f in group) != sorted(entry["review"]):
            raise ValueError(f"Review fields changed for {name}: {entry['review']}")
        if (fields[0] or fields[1]) and "default" not in entry["rustSlots"]:
            raise ValueError(f"No default content for {name}")
        if sorted(fields[3]) != entry.get("checkForwarding", {}).get("slots", []):
            raise ValueError(f"Root forwarding changed for {name}")
        for category, names in zip(("default", "composition", "internal", "forwarding", "missing"),
                                   fields, strict=True):
            counts[category] += len(names)
    if remaining:
        raise ValueError(f"Missing reviews: {sorted(remaining)}")
    return counts


if __name__ == "__main__":
    document = ROOT / "docs/slot-review.zh-CN.md"
    print(dict(review(inventory(ROOT), document.read_text(encoding="utf-8"))))
