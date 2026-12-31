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
    decl = re.search(rf"^(?:export )?declare type {name}Slots = (.+)$", source, re.M)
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


def resolve_slots(name, sources, parents=()):
    """Trace the pinned component's public props when the barrel omits its slot type."""
    if name in parents:
        raise ValueError(f"Cyclic props declaration: {name}")
    source = sources[name]
    own = re.search(rf"^(?:export )?declare type {name}Slots = ", source, re.M)
    if own:
        return name, slot_names(name, sources)
    if re.search(rf"^export declare const {name}: [\w.]+<TextPresetProps>;", source, re.M):
        if "type TextPresetProps = Omit<TextProps, 'font' | 'size' | 'weight'>" not in source:
            raise ValueError("Changed text preset declaration")
        return "Text", slot_names("Text", sources)
    declaration = re.search(rf"^export declare type {name}Props = (.+)$", source, re.M)
    if not declaration:
        return None, set()
    body = declaration[1]
    slots = re.match(r"ComponentProps<(?:Partial<)?(\w+)Slots>", body)
    inherited = re.match(r"(\w+)Props(?:;| & )", body)
    if slots:
        return slots[1], slot_names(slots[1], sources)
    if inherited:
        return resolve_slots(inherited[1], sources, (*parents, name))
    omitted = re.match(r"Omit<(\w+)Props, ('\w+'(?: \| '\w+')*)>", body)
    if omitted:
        base, fields = resolve_slots(omitted[1], sources, (*parents, name))
        return base, fields.difference(re.findall(r"'(\w+)'", omitted[2]))
    selected = re.match(r"Omit<ComponentProps<Pick<(\w+)Slots, ('\w+'(?: \| '\w+')*)>>, '(\w+)'>", body)
    if selected:
        base = selected[1]
        keys = set(re.findall(r"'(\w+)'", selected[2]))
        if not keys <= slot_names(base, sources):
            raise ValueError(f"Invalid props selection in {name}")
        return base, keys - {selected[3]}
    return None, set()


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
    library = root / "tools/reference/node_modules/@fluentui"
    package = library / "react-components"
    version = json.loads(read(package / "package.json"))["version"]
    if version != catalog["react"]:
        raise ValueError("Mismatched reference version")
    barrel = read(package / "dist/index.d.ts")
    owners = dict(re.findall(r"import \{ (\w+)Slots \} from '@fluentui/([\w-]+)';", barrel))
    components = dict(re.findall(r"import \{ (\w+) \} from '@fluentui/([\w-]+)';", barrel))
    for name in catalog["publicEntries"]:
        if name in components:
            owners.setdefault(name, components[name])
    docs = {owner: read(library / owner / "dist/index.d.ts") for owner in sorted(set(owners.values()))}
    sources = {name: docs[owner] for name, owner in owners.items()}
    entries = {}
    for name, path in catalog["publicEntries"].items():
        key = "R" + name
        api = contracts[key]
        if api["source"] != "crates/rufluent/" + path:
            raise ValueError(f"Different source for {name}")
        entry = entries[key] = dict(rustSlots=api["slots"])
        entry["package"] = owners.get(name)
        base, names = resolve_slots(name, sources) if name in sources else (None, set())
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
