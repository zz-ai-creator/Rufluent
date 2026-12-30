"""Join the exported Rust component interfaces with documented usage and direct examples."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import tomllib

import ruvis_pin

ROOT = Path(__file__).resolve().parents[1]
KIT = ROOT / "crates/rufluent"
TYPES = {
    "Int": "i32", "Bool": "bool", "String": "String", "F64": "f64", "F32": "f32",
    "Strings": "Vec<String>", "StringPairs": "Vec<(String, String)>",
}
GUIDES = {"RDropdown", "RCombobox", "RButton", "RIcon", "RNavItem", "RCheckbox", "RSwitch",
          "RSearchBox", "RTableRow", "RTableHeaderCell", "RNavDivider", "RDivider"}
LISTS = ("layout", "accessibility", "keyboard", "binding", "pitfalls", "composition")


def contract(api):
    abi = api["rustAbi"]
    inputs = api["props"] | api["models"]
    handlers = abi["handlerArguments"]
    if (abi["version"] != 1 or inputs.keys() != abi["inputs"].keys()
            or handlers.keys() != api["emits"].keys() or handlers.keys() != abi["events"].keys()
            or not abi.get("eventObjects", {}).keys() <= handlers.keys()):
        raise ValueError("Incomplete Rust interface")
    props = {}
    for key, spec in inputs.items():
        value = dict(type=TYPES[abi["inputs"][key]], required=spec["required"])
        if spec["default"] is not None:
            value["default"] = spec["default"]
        props[key] = value
    events = {}
    for key, args in handlers.items():
        if len(args) != len(abi["events"][key]):
            raise ValueError(f"Missing handler arguments for {key}")
        event = dict(arguments=args)
        if key in abi.get("eventObjects", {}):
            index, kind = abi["eventObjects"][key]
            if not 0 <= index < len(args) or args[index] != kind:
                raise ValueError(f"Inconsistent native event object for {key}")
            event["eventObjectIndex"] = index
        events[key] = event
    return dict(inputs=props, models=sorted(api["models"]), slots=api["slots"], events=events)


def validate_usage(name, usage, references, provider, styles):
    if (not isinstance(usage["focus"], str) or not usage["focus"].strip()
            or any(not isinstance(usage[k], list) or not usage[k]
                   or not all(isinstance(s, str) and s.strip() for s in usage[k]) for k in LISTS)):
        raise ValueError(f"Missing guidance for {name}")
    if usage["example"] not in references["examples"]:
        raise ValueError(f"Example must use {name} directly")
    tokens = usage["tokens"]
    if not isinstance(tokens, list) or len(tokens) != len(set(tokens)):
        raise ValueError(f"Invalid token list for {name}")
    for token in tokens:
        if token not in provider or token not in styles:
            raise ValueError(f"Unknown or unused token {token} for {name}")


def style_tokens(source, public):
    text = source.read_text(encoding="utf-8")
    # Include styles of immediate children, such as the required mark on RLabel.
    template = re.split(r"<(?:script|style)\b", text, maxsplit=1)[0]
    children = set(re.findall(r"<(R\w+)\b", template)) & public.keys()
    styles = []
    for component in [source, *(KIT/public[name] for name in children)]:
        body = component.read_text(encoding="utf-8")
        styles.append(body)
        for path in re.findall(r'<style\b[^>]*\bsrc="([^"]+)"', body):
            styles.append((component.parent/path).read_text(encoding="utf-8"))
    return set(re.findall(r"var\(\s*(--[\w-]+)", "\n".join(styles)))


def generate(exported, catalog, guides):
    package = tomllib.loads((KIT/"Cargo.toml").read_text(encoding="utf-8"))["package"]
    public = package["metadata"]["ruvue"]["components"]
    items = exported["exports"]
    if (not exported["ok"] or exported["package"] != package["name"] or exported["schemaVersion"] != 1
            or {item["name"] for item in items} != public.keys() or len(items) != len(public)):
        raise ValueError("Unexpected component exports")
    if not GUIDES <= guides.keys() <= public.keys():
        raise ValueError("Missing or unknown usage guides")
    css = (KIT/"src/provider.css").read_text(encoding="utf-8")
    provider = set(re.findall(r"(--[\w-]+)\s*:", css))
    data = {}
    for item in sorted(items, key=lambda i: i["name"]):
        name = item["name"]
        source = KIT/public[name]
        if item["kind"] != "component" or item["module"] != package["name"]:
            raise ValueError(f"Unexpected export {name}")
        component = dict(source=source.relative_to(ROOT).as_posix(),
                         rustImport=f"use rufluent::views::{name};", **contract(item["api"]))
        if name in guides:
            usage = guides[name]
            validate_usage(name, usage, catalog["templateReferences"][name], provider, style_tokens(source, public))
            component["usage"] = usage
        data[name] = component
    return dict(schemaVersion=1, package=exported["package"], version=exported["version"], components=data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cli", type=Path, help="Ruvue CLI built from the workspace's pinned checkout")
    parser.add_argument("--check", action="store_true", help="Fail on a stale index without writing it")
    args = parser.parse_args()
    catalog = json.loads((ROOT/"docs/catalog.json").read_bytes())
    guides = json.loads((ROOT/"tools/component_usage.json").read_bytes())
    # exports resolves the workspace. Reject stale source or lock inputs before
    # invoking the CLI so a documentation check cannot refresh Cargo.lock.
    ruvis_pin.check_renderer("git")
    raw = subprocess.check_output([args.cli.resolve(strict=True), "exports", "-p", "rufluent", "--json"], cwd=ROOT)
    index = generate(json.loads(raw), catalog, guides)
    rendered = json.dumps(index, ensure_ascii=False, indent=2) + "\n"
    target = ROOT/"docs/contracts.json"
    if catalog["contracts"] != target.name:
        raise ValueError("Refresh docs/catalog.json first")
    if args.check:
        if target.read_text(encoding="utf-8") != rendered:
            raise SystemExit("Refresh docs/contracts.json with tools/component_contracts.py CLI")
    else:
        target.write_bytes(rendered.encode("utf-8"))
    print(len(index["components"]), "component interfaces,", len(guides), "usage guides")


if __name__ == "__main__":
    main()
