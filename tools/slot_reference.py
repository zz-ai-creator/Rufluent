"""Offline import of public documentation provided as plain text, for reference upgrades only."""
import hashlib
import re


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


def extract(names, packages):
    """Map Fluent package names to (version, public documentation bytes)."""
    version, raw = packages["react-components"]
    barrel = raw.decode("utf-8")
    owners = dict(re.findall(r"import \{ (\w+)Slots \} from '@fluentui/([\w-]+)';", barrel))
    components = dict(re.findall(r"import \{ (\w+) \} from '@fluentui/([\w-]+)';", barrel))
    for name in names:
        if name in components:
            owners.setdefault(name, components[name])
    used = sorted(set(owners.values()) | {"react-components"})
    docs = {owner: packages[owner][1].decode("utf-8") for owner in used}
    sources = {name: docs[owner] for name, owner in owners.items()}
    rows = {}
    for name in sorted(names):
        base, fields = resolve_slots(name, sources) if name in sources else (None, set())
        rows[name] = [owners.get(name), base, sorted(fields)]
    return dict(react=version, packages={
        key: [packages[key][0], hashlib.sha256(packages[key][1]).hexdigest()] for key in used
    }, components=rows)
