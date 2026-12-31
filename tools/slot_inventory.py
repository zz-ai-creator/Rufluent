"""Index documented Fluent slots against the Rust catalog, without running a renderer.

Names alone cannot establish equivalent behavior. Keep unresolved entries explicit.
"""
import hashlib
import json
from pathlib import Path
import re
from collections import Counter

ROOT = Path(__file__).resolve().parents[1]


def slot_names(name, sources, parents=()):
    """Read only the declaration forms used by the pinned public documentation."""
    if name in parents:
        raise ValueError(f"Cyclic slot declaration: {name}")
    source = sources[name]
    decl = re.search(rf"^export declare type {name}Slots = (.+)$", source, re.M)
    if not decl:
        raise ValueError(f"No direct type declaration for {name}Slots")
    head = decl[1]
    fields = set()
    if head.endswith("{"):
        body, end, _ = source[decl.end():].partition("\n};")
        if not end:
            raise ValueError(f"Unterminated {name}Slots")
        body = re.sub(r"/\*.*?\*/", "", body, flags=re.S)
        for line in body.splitlines():
            if not line.startswith("    ") or not line[4:5].strip() or line.startswith("    }"):
                continue
            match = re.match(r"    (\w+)\??:", line)
            if not match:
                raise ValueError(f"Unrecognized member in {name}Slots: {line}")
            # Some published slot objects also contain ordinary state flags.
            if "Slot<" in line:
                fields.add(match[1])
            elif not line.endswith(": boolean;"):
                raise ValueError(f"Unclassified field in {name}Slots: {line}")
        head = head[:-1].removesuffix(" & ")
    elif head == "{};":
        return fields
    else:
        head = head.removesuffix(";")
    if head:
        for base in re.split(r"(?<=>) \| (?=Pick<)", head):
            pick = re.fullmatch(r"Pick<(\w+)Slots, ('\w+'(?: \| '\w+')*)>", base)
            if pick:
                keys = set(re.findall(r"'(\w+)'", pick[2]))
                if not keys <= slot_names(pick[1], sources, (*parents, name)):
                    raise ValueError(f"Invalid slot selection in {name}Slots")
                fields.update(keys)
            elif re.fullmatch(r"\w+Slots", base) and base[:-5] in sources:
                fields.update(slot_names(base[:-5], sources, (*parents, name)))
            else:
                raise ValueError(f"Unresolved base in {name}Slots: {base}")
    return fields


def inventory(root):
    hashes = {}

    def read(path):
        raw = path.read_bytes()
        hashes[path.relative_to(root).as_posix()] = hashlib.sha256(raw).hexdigest()
        return raw.decode("utf-8")

    catalog = json.loads(read(root / "docs/catalog.json"))
    contracts = json.loads(read(root / "docs/contracts.json"))["components"]
    library = root / "tools/reference/node_modules/@fluentui"
    package = library / "react-components"
    version = json.loads(read(package / "package.json"))["version"]
    if version != catalog["react"]:
        raise ValueError("Mismatched reference version")
    barrel = read(package / "dist/index.d.ts")
    owners = dict(re.findall(r"import \{ (\w+)Slots \} from '@fluentui/([\w-]+)';", barrel))
    docs = {owner: read(library / owner / "dist/index.d.ts") for owner in sorted(set(owners.values()))}
    sources = {name: docs[owner] for name, owner in owners.items()}
    entries = {}
    for name, path in catalog["publicEntries"].items():
        key = "R" + name
        api = contracts[key]
        if api["source"] != "crates/rufluent/" + path:
            raise ValueError(f"Different source for {name}")
        entry = entries[key] = dict(rustSlots=api["slots"])
        if name not in owners:
            entry["status"] = "noMatchingDeclaration"
            continue
        entry["package"] = owners[name]
        names = slot_names(name, sources) - {"root"}
        motion = {key for key in names if key.endswith("Motion")}
        names -= motion
        slots = names.intersection(api["slots"])
        inputs = (names - slots).intersection(api["inputs"])
        review = names - slots - inputs
        entry.update(status="review" if review else "indexed", sameSlot=sorted(slots),
                     sameInput=sorted(inputs), review=sorted(review), deferredMotion=sorted(motion))
    totals = {kind: sum(len(e.get(kind, [])) for e in entries.values())
              for kind in ("sameSlot", "sameInput", "review", "deferredMotion")}
    return dict(version=version, totals=totals, sources=hashes, counts=Counter(e["status"] for e in entries.values()),
                entries=entries, additionalRustExports=sorted(contracts.keys() - entries.keys()))


if __name__ == "__main__":
    print(json.dumps(inventory(ROOT), indent=2, ensure_ascii=False))
