"""Exercise unchanged image sources with assets in the declaring package.

Keep this diagnostic separate from the cross-package acceptance test.
"""
from pathlib import Path
import json
import os
import shutil
import subprocess
import sys

from PIL import Image
from evidence import digest

cli, renderer, engine = sys.argv[1:]
os.environ["CARGO_NET_OFFLINE"] = "true"
os.environ.setdefault("RUVUE_CACHE_DIR", str(Path("target/ruvue").resolve()))
app = Path("examples/images")
root = Path("target/images-local")
root.mkdir(parents=True, exist_ok=True)
library = Path("crates/rufluent")
for name in ("components/foundations/RImage.ruvue","components/foundations/RAvatar.ruvue",
             "icons/RPerson.ruvue","icons/LICENSE.txt","licenses/react-avatar.txt","licenses/react-image.txt"):
    dest = root / name
    dest.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(library / name, dest)
    assert digest(library / name) == digest(dest)
shutil.copytree(app/"assets", root/"assets", dirs_exist_ok=True)
(root/"src").mkdir(exist_ok=True)
(root/"src/lib.rs").write_text("//! Standalone image test.\n")
(root/"Cargo.toml").write_text('[workspace]\n[package]\nname="images-local"\nversion="0.1.0"\nedition="2024"\n[package.metadata.ruvue]\nentry="src/App.ruvue"\n')
source = (app/"src/App.ruvue").read_text()
source = source.replace('import { RImage, RAvatar, RButton } from "rufluent"', """
import RImage from '../components/foundations/RImage.ruvue'
import RAvatar from '../components/foundations/RAvatar.ruvue'""").replace(
    'import { LibraryTile } from "image-kit"', '').replace('<LibraryTile/>', '')
for label in ('Change','Fail','Reset'):
    source = source.replace(f'<RButton label="{label}" @pressed="{label.lower()}"/>',
        f'<div role="button" aria-label="{label}" @click="{label.lower()}"><text>{label}</text></div>')
entry = root/"src/App.ruvue"
entry.write_text(source)
scenario = json.loads((app/"test.json").read_bytes())
steps = []
for index, step in enumerate(scenario):
    steps.append(step)
    if "assertVisible" in step and step["assertVisible"] != "AL":
        steps.append({"screenshot": (root/f"{engine}-{index}.png").as_posix()})
path = root/f"{engine}.json"
path.write_bytes(json.dumps(steps).encode())
result = subprocess.run([cli,"test",str(entry),"--ruvis-path",renderer,"--engine",engine,
                         "--scenario",str(path),"--json"],capture_output=True,timeout=150)
path.with_suffix(".log").write_bytes(result.stdout+result.stderr)
data = json.loads(result.stdout)
events = [e["name"] for e in data.get("events",[])]
print(engine, data["ok"], events, str(data["diagnostics"])[:500])
assert data["ok"] and len(data["steps"]) == len(steps)
assert events == ["load"]*8 + ["error"]*2 + ["load"]*2

for index, expected in ((0, "107c10"), (2, "0078d4"), (7, "107c10")):
    pixels = Image.open(root/f"{engine}-{index}.png").convert("RGB")
    for left in (16,316):
        actual = bytes(pixels.getpixel((left+12,40))).hex()
        assert actual == expected, (index,left,actual)
