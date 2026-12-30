"""Inventory the pinned React entry point independently of legacy exports."""
import json
import re
from pathlib import Path
import subprocess
import sys
import tomllib

root = Path(__file__).resolve().parents[1]
kit = root / "crates/rufluent"
manifest = tomllib.loads((kit / "Cargo.toml").read_text())
public = manifest["package"]["metadata"]["ruvue"]["components"]
inventory_path = root / "docs/inventory.json"
inventory = json.loads(inventory_path.read_bytes())
legacy = inventory["exports"]
reference = root / "tools/reference"
version, names = json.loads(subprocess.check_output([
    "node", "-e", """
    const lib = require('@fluentui/react-components')
    const version = require('./node_modules/@fluentui/react-components/package.json').version
    console.log(JSON.stringify([version,Object.keys(lib).filter(k=>/^[A-Z]/.test(k)).sort()]))
    """
], cwd=reference))
if version != json.loads((reference / "package.json").read_text())["dependencies"]["@fluentui/react-components"]:
    raise SystemExit("Install the pinned Fluent UI reference first")

constants = {name for name in names if name.startswith("DATA_")}
components = [name for name in names if name not in constants]
for name, path in public.items():
    if not (kit / path).is_file():
        raise SystemExit(f"Missing entry point {name}: {path}")

# Keep the historical export list independent of the current public manifest.
for name in legacy:
    entry = "pending"
    if name in public:
        entry = {"component": name, "react": name[1:], "source": public[name]}
        if name in ("RHighContrast", "RTheme"):
            entry.update(react=None, reference="FluentProvider", shared="RFluentProvider")
        if name == "RMenuSubTrigger":
            entry.update(react=None, reference="MenuTrigger + MenuItem", shared="RMenuItem")
        if name == "RIcon":
            entry.update(react=None, reference="@fluentui/react-icons")
        if name != "RText" and public[name].startswith("src/typography/"):
            entry["shared"] = "RText"
    legacy[name] = entry
inventory_content = json.dumps(inventory, indent=2) + "\n"
if "--check" in sys.argv:
    if inventory_path.read_text() != inventory_content:
        raise SystemExit("Refresh docs/inventory.json with python tools/catalog.py")
else:
    inventory_path.write_bytes(inventory_content.encode())

def template_uses(directory):
    """Index literal opening tags in source templates, excluding scripts and comments."""
    uses = {name: [] for name in public}
    for file in sorted(directory.glob("*/src/**/*.rv"), key=lambda p: p.as_posix()):
        text = re.sub(r"<!--.*?-->", "", file.read_text(encoding="utf-8"), flags=re.S)
        markup = re.split(r"<(?:script|style)\b", text, maxsplit=1)[0]
        for name in set(re.findall(r"<(R\w+)\b", markup)) & public.keys():
            uses[name].append(file.relative_to(root).as_posix())
    return uses


examples = template_uses(root / "examples")
gallery = template_uses(root / "apps")
parents = template_uses(root / "crates")
catalog = {
    "react": version,
    "contracts": "contracts.json",
    "constants": sorted(constants),
    "publicEntries": {name: public.get("R" + name) for name in components},
    "legacyWithoutDirectMatch": sorted(set(legacy) - {"R" + name for name in components}),
    "templateReferences": {
        name: {
            "examples": examples[name],
            "gallery": gallery[name],
            "composedBy": parents[name],
        }
        for name in sorted(public)
    },
    "additionalExports": sorted(set(public) - {"R" + name for name in components}),
}
path = root / "docs/catalog.json"
content = json.dumps(catalog, indent=2) + "\n"
if "--check" in sys.argv:
    if path.read_text() != content:
        raise SystemExit("Refresh docs/catalog.json with python tools/catalog.py")
else:
    path.write_bytes(content.encode())
print(sum(bool(p) for p in catalog["publicEntries"].values()), "of", len(components),
      "React entry points mapped by name. This does not measure parity.")
