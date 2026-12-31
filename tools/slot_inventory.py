"""Index documented Fluent slots against the Rust catalog, without running a renderer.

Names alone cannot establish equivalent behavior. Keep unresolved entries explicit.
"""
import hashlib
import json
from pathlib import Path
import re
from collections import Counter

ROOT = Path(__file__).resolve().parents[1]


def forwarding_candidates(template, contracts, review):
    """Only consider a component at the root, never an unrelated nested child."""
    match = re.match(r"\s*<template>\s*<(R\w+)\b", template)
    if match and match[1] in contracts:
        common = set(contracts[match[1]]["slots"]).intersection(review)
        if common:
            return dict(component=match[1], slots=sorted(common))
    return None


def inventory(root):
    hashes = {}

    def read(path):
        raw = path.read_bytes()
        hashes[path.relative_to(root).as_posix()] = hashlib.sha256(raw).hexdigest()
        return raw.decode("utf-8")

    catalog = json.loads(read(root / "docs/catalog.json"))
    contracts = json.loads(read(root / "docs/contracts.json"))["components"]
    reference = root / "tools/reference"
    index = json.loads(read(reference / "fluent-slots.json"))
    lock = json.loads(read(reference / "package-lock.json"))["packages"]
    version = index["react"]
    if version != catalog["react"] or version != lock["node_modules/@fluentui/react-components"]["version"]:
        raise ValueError("Mismatched reference version")
    for package, (release, checksum) in index["packages"].items():
        if (lock["node_modules/@fluentui/" + package]["version"] != release
                or not re.fullmatch(r"[0-9a-f]{64}", checksum)):
            raise ValueError(f"Invalid reference package: {package}")
    if index["components"].keys() != catalog["publicEntries"].keys():
        raise ValueError("Reference component set differs from catalog")
    entries = {}
    for name, path in catalog["publicEntries"].items():
        key = "R" + name
        api = contracts[key]
        if api["source"] != "crates/rufluent/" + path:
            raise ValueError(f"Different source for {name}")
        entry = entries[key] = dict(rustSlots=api["slots"])
        owner, base, fields = index["components"][name]
        if ((owner is not None and owner not in index["packages"])
                or (not base and fields) or (base and not owner) or fields != sorted(set(fields))):
            raise ValueError(f"Invalid slot reference for {name}")
        entry["package"] = owner
        names = set(fields)
        if not base:
            entry["status"] = "noMatchingDeclaration"
            continue
        entry["slotDeclaration"] = base + "Slots"
        names.discard("root")
        motion = {key for key in names if key.endswith("Motion")}
        names -= motion
        slots = names.intersection(api["slots"])
        inputs = (names - slots).intersection(api["inputs"])
        review = names - slots - inputs
        if review:
            candidate = forwarding_candidates(read(root / api["source"]), contracts, review)
            if candidate:
                entry["checkForwarding"] = candidate
        entry.update(status="review" if review else "indexed", sameSlot=sorted(slots),
                     sameInput=sorted(inputs), review=sorted(review), deferredMotion=sorted(motion))
    totals = {kind: sum(len(e.get(kind, [])) for e in entries.values())
              for kind in ("sameSlot", "sameInput", "review", "deferredMotion")}
    return dict(version=version, totals=totals, sources=hashes, counts=Counter(e["status"] for e in entries.values()),
                entries=entries, additionalRustExports=sorted(contracts.keys() - entries.keys()))


if __name__ == "__main__":
    print(json.dumps(inventory(ROOT), indent=2, ensure_ascii=False))
