"""Replay the public Rust consumer against a stable React typography capture."""
from context_regions import context_bounds
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from PIL import Image, ImageChops

import tomllib

import ruvis_pin

kit = Path("crates/rufluent")
exports = tomllib.loads((kit / "Cargo.toml").read_text())["package"]["metadata"]["ruvue"]["components"]
labels = sys.argv[-1] == "--labels"
if labels:
    sys.argv.pop()
    suite, count = "labels", 9
    assert "RLabel" in exports
else:
    suite, count = "typography", 18
    inventory = json.loads(Path("docs/inventory.json").read_bytes())["exports"]
    variants = {name: item["react"] for name,item in inventory.items()
                if isinstance(item,dict) and item.get("shared") == "RText"}
    assert len(variants) == 17 and "RText" in exports
    assert variants.keys() <= exports.keys()
    subprocess.run([sys.executable, "tools/text_presets.py", "--check"], check=True)
    consumer = Path("examples/typography/src/App.rv").read_text()
    assert "<RText>Text</RText>" in consumer
    for public, react in variants.items():
        assert f'<{public}>{react}</{public}>' in consumer


cli, renderer, reference = sys.argv[1:]
env = ruvis_pin.environment(renderer)
reference = Path(reference)
root = Path(tempfile.mkdtemp(dir="target/rust", prefix=suite+"-native-")).resolve()
print(root, flush=True)
if not __debug__:
    raise RuntimeError("Enable assertions")
report = {"cases": {}, "issues": []}
for key in ("light-1", "light-2", "dark-1", "dark-2"):
    theme, ratio = key.split("-")
    scale = int(ratio)
    web = json.loads((reference / f"{key}.json").read_bytes())
    source = reference / f"{key}.png"
    assert web["frames"] == [hashlib.sha256(source.read_bytes()).hexdigest()] * 5
    assert web["version"] == "9.75.0" and len(web["rows"]) == count
    target = root / source.name
    steps = json.loads(Path(f"examples/{suite}/test.json").read_bytes())
    steps.insert(count, {"screenshot": target.as_posix()})
    scenario = root / f"{key}.json"
    scenario.write_text(json.dumps(steps))
    result = subprocess.run([cli, "test", "-p", f"rufluent-{suite}", "--engine", "native",
                             *ruvis_pin.renderer_args(renderer), "--theme", theme, "--scale", ratio,
                             "--scenario", str(scenario), "--json"], capture_output=True, env=env)
    (root / f"{key}.trace.json").write_bytes(result.stdout)
    data = json.loads(result.stdout)
    assert data["ok"], str(data["diagnostics"])[:500]
    assert data["behavior"] == "rust" and not data["requiresVm"]
    assert len(data["steps"]) == len(steps) and all(s["ok"] for s in data["steps"])
    ruvis_pin.record_hosts(data, renderer, env, root / f"{key}.pin.json", root / f"{key}.trace.json")
    if labels:
        tree = subprocess.check_output([cli, "tree", "-p", "rufluent-labels", "--engine", "native",
                                        *ruvis_pin.renderer_args(renderer), "--theme", theme, "--scale", ratio, "--json"], env=env)
        (root / f"{key}.tree.json").write_bytes(tree)
        elements = json.loads(tree)["elements"]
        markers = [e for e in elements if e["label"] in ("*", "+", "!")]
        assert [e["label"] for e in markers] == ["*", "*", "*", "+", "!"]
        assert all(e["accessibilityHidden"] for e in markers)
    a, b = [Image.open(p).convert("RGB") for p in (source, target)]
    assert a.size == b.size
    diff = ImageChops.difference(a, b)
    diff.save(root / f"{key}-diff.png")
    case = report["cases"][key] = {"rows": {}, "exact": sum(max(c)>0 for c in diff.get_flattened_data())}
    for row, actual in zip(web["rows"], data["steps"][:count], strict=True):
        label = row["label"]
        assert actual["label"] == label
        if labels:
            sem = actual["semantics"]
            assert sem["role"] == "Label" and sem["name"] == label and not sem["accessibilityHidden"]
            assert sem["labelFor"] == ("account" if label == "Account" else None)
        box = actual["layoutBounds"]
        def edges(r):
            return r["x"], r["y"], r["x"] + r["width"], r["y"] + r["height"]
        edge = max(abs(x-y) for x,y in zip(edges(row), edges(box)))
        x,y,right,bottom = edges(row)
        region = diff.crop(context_bounds(diff.size, scale, (x, y, right, bottom), 4))
        over = sum(max(rgb)>8 for rgb in region.get_flattened_data())
        fraction = over / (region.width * region.height)
        case["rows"][label] = dict(edge=edge, fraction=fraction, peak=max(m[1] for m in region.getextrema()))
        if edge>1 or fraction>0.01:
            report["issues"].append([key,label,"layout or pixels",edge,fraction])
        for prop in ("fontSize","fontWeight","lineHeight"):
            if actual["style"].get(prop) != row[prop]:
                report["issues"].append([key,label,prop,actual["style"].get(prop),row[prop]])
    print(key,case["exact"],max(x["edge"] for x in case["rows"].values()))
    (root / "report.json").write_text(json.dumps(report,indent=2))
if report["issues"]:
    print(len(report["issues"]),report["issues"][:5])
    sys.exit(1)
