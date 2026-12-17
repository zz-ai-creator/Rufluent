"""Verify asset ownership independently of RImage and RAvatar forwarding."""
from pathlib import Path
import json
import os
import subprocess
import sys

from PIL import Image
from evidence import digest

cli, renderer = sys.argv[1:]
os.environ["CARGO_NET_OFFLINE"] = "true"
os.environ.setdefault("RUVUE_CACHE_DIR", str(Path("target/ruvue").resolve()))
root = Path(".local/m13/images")
root.mkdir(parents=True, exist_ok=True)
app = Path("examples/images")
source = app / "src/Origins.ruvue"
fixture = app / "origins.json"
palette = ["0078d4","ffb900","d13438","107c10","d13438","107c10","0078d4","ffb900"]
report = dict(cliSha256=digest(Path(cli)),cases={},sources={
    p.as_posix(): digest(p) for p in (source,fixture,app/"kit/src/LocalTile.ruvue",
        app/"kit/assets/bands.png",app/"assets/bands.png",Path(__file__).resolve().relative_to(Path.cwd()))
})
for engine in ("quickjs","v8"):
    scenario = json.loads(fixture.read_bytes())
    image = root / f"origins-{engine}.png"
    image.unlink(missing_ok=True)
    scenario[-1]["screenshot"] = image.as_posix()
    path = image.with_suffix(".json")
    path.write_bytes(json.dumps(scenario).encode())
    data = json.loads(subprocess.check_output([cli,"test",str(source),"--ruvis-path",renderer,
        "--engine",engine,"--scenario",str(path),"--json"],timeout=150))
    assert data["ok"] and data["engine"] == engine and len(data["steps"]) == len(scenario)
    pixels = Image.open(image).convert("RGB")
    assert pixels.size == (256,64)
    colors = [bytes(pixels.getpixel((x,24))).hex() for x in range(6,96,12)]
    assert colors == palette, colors
    report["cases"][engine] = dict(colors=colors,sha256=digest(image))
    print(engine,colors)
Path("catalog/image-origins.json").write_bytes((json.dumps(report,indent=2)+"\n").encode())
