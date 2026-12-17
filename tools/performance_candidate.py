"""Compare a native candidate to the recorded application frames."""
from pathlib import Path
import json
import sys

from PIL import Image, ImageChops
from performance_fixtures import ROOT, generate, sha
from performance_visual import capture, verify_saved

cli, ruvis, engine = sys.argv[1:]
if sys.flags.optimize:
    raise RuntimeError("Assertions must be enabled")
sources = generate(check=True)["sources"]
reference = ROOT / ("visual-" + engine) / "app"
base = json.loads((reference / "result.json").read_bytes())
assert base["sources"] == sources and base["engine"] == engine
verify_saved(reference.parent, "app", engine, base)
out = ROOT / ("candidate-" + engine)
record = capture(cli, ruvis, engine, "app", out)
assert record["frames"].keys() == base["frames"].keys() and len(record["frames"]) == 10
assert record["boxes"] == base["boxes"] == 103 and record["pressed"] == base["pressed"]
record.update(engine=engine, sources=sources, cli=sha(Path(cli).read_bytes()), baselineCli=base["cli"])
renderer = Path(ruvis)
record["renderer"] = sha(b"".join(p.relative_to(renderer).as_posix().encode() + bytes.fromhex(sha(p.read_bytes()))
    for p in sorted((renderer / "crates").rglob("*.rs"))))
for key, frame in record["frames"].items():
    path = out / "app" / (key + ".png")
    old = Image.open(reference / path.name).convert("RGB")
    assert sha(old.tobytes()) == base["frames"][key]["rgb"]
    diff = ImageChops.difference(old, Image.open(path).convert("RGB"))
    r, g, b = diff.split()
    frame["changed"] = 800 * 600 - ImageChops.lighter(ImageChops.lighter(r,g),b).histogram()[0]
    if frame["changed"]:
        diff.save(path.with_name(key + "-candidate-diff.png"))
target = Path("catalog") / f"performance-candidate-{engine}.json"
target.write_bytes((json.dumps(record, indent=2) + "\n").encode())
print(engine, record["boxes"], {k:f["changed"] for k,f in record["frames"].items()})
assert not any(frame["changed"] for frame in record["frames"].values())
