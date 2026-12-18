"""Run the frozen row workload and compare native RGB frames without tolerances."""
import json
import sys
from pathlib import Path

from PIL import Image, ImageChops
from performance_fixtures import APP, ROOT, VARIANTS, generate, sha
from subprocess import run


def workload(directory):
    steps, expected, frames = [], {}, {}

    def frame(name):
        path = directory / (name + ".png")
        frames[name] = path
        steps.append({"screenshot": path.as_posix()})

    def inspect(label, bounds):
        expected[len(steps)] = (label, bounds)
        steps.append({"inspect": label})

    inspect("Search", [1, 1, 798, 30])
    frame("start")
    steps.extend([{"focus":"Search"}, {"type":"a"}, {"assertSemantics":{"label":"Search","value":"a"}}])
    frame("edit")
    steps.append({"click":"Row 001"})
    frame("batch")
    offset = 0
    for i in range(100):
        if i * 32 - offset >= 544:
            target = min(i * 32, 2632)
            steps.append({"wheel":{"at":[400,300],"deltaY":target-offset}})
            offset = target
            frame("scroll-" + str(offset))
        inspect(f"Item {i+1:03}", [0, 32+i*32-offset, 800, 32])
    steps.append({"click":"Item 100"})
    inspect("Row 100", [0,568,800,32])
    frame("recovery")
    steps.extend([{"wheel":{"at":[400,300],"deltaY":-2632}}, {"assertSemantics":{"label":"Search","value":"a"}}])
    inspect("Row 001", [0,32,800,32])
    frame("return")
    return steps, expected, frames


def validate(data, engine, entry, steps, expected):
    if sys.flags.optimize:
        raise RuntimeError("Assertions must be enabled")
    assert data["backend"] == "ruvis" and Path(data["entry"]).samefile(entry)
    assert [step["action"] for step in data["steps"]] == [next(iter(step)) for step in steps]
    assert all(step["ok"] for step in data["steps"])
    assert [(e["sequence"], e["name"], e["key"], e["args"]) for e in data["events"]] == [
        (1, "update:modelValue", "", ["a"]),
        (2, "pressed", "1", ["Row 001"]),
        (3, "pressed", "100", ["Item 100"]),
    ]
    assert data["ok"] and data["engine"] == engine and len(data["steps"]) == len(steps)
    for index, (label, box) in expected.items():
        step = data["steps"][index]
        assert step["semantics"]["name"] == label and step["ok"], step
        assert [step["bounds"][k] for k in ("x","y","width","height")] == box, step
    events = [e["args"] for e in data["events"] if e["name"] == "pressed"]
    assert events == [["Row 001"],["Item 100"]], events
    return events


def measure(directory, reference, frames, expected, events, save=False):
    record = {"boxes":len(expected), "pressed":events, "frames":{}}
    for name, path in frames.items():
        image = Image.open(path).convert("RGB")
        assert image.size == (800,600)
        diff = ImageChops.difference(image, Image.open(reference / path.name).convert("RGB"))
        r, g, b = diff.split()
        count = 800 * 600 - ImageChops.lighter(ImageChops.lighter(r,g),b).histogram()[0]
        if count and save:
            diff.save(directory / (name + "-diff.png"))
        record["frames"][name] = {"rgb":sha(image.tobytes()),"changed":count}
    return record


def capture(cli, ruvis, engine, variant, out):
    entry = ROOT / variant / "App.ruvue"
    directory = out / variant
    directory.mkdir(parents=True, exist_ok=True)
    steps, expected, frames = workload(directory)
    for path in frames.values():
        path.unlink(missing_ok=True)
    (directory / "result.json").unlink(missing_ok=True)
    scenario = directory / "steps.json"
    scenario.write_text(json.dumps(steps), encoding="utf8")
    source = ["--manifest-path", str(directory.parent.parent/"app/Cargo.toml")] if variant=="app" else [str(entry)]
    result = run([cli,"test",*source,"--backend","ruvis","--engine",engine,"--ruvis-path",ruvis,
                  "--theme","light","--scale","1","--scenario",str(scenario),"--json"],
                 capture_output=True, encoding="utf8", timeout=160)
    (directory / "raw.json").write_text(result.stdout, encoding="utf8")
    if result.returncode:
        raise RuntimeError(result.stderr[-500:] + result.stdout[-500:])
    events = validate(json.loads(result.stdout), engine, entry, steps, expected)
    return measure(directory, out / "app", frames, expected, events, save=True)


def verify_saved(out, variant, engine, record):
    directory = out / variant
    entry = ROOT / variant / "App.ruvue"
    steps, expected, frames = workload(directory)
    if json.loads((directory / "steps.json").read_bytes()) != steps:
        raise ValueError("Scenario mismatch: " + variant)
    events = validate(json.loads((directory / "raw.json").read_bytes()), engine, entry, steps, expected)
    actual = measure(directory, out / "app", frames, expected, events)
    if any(record[k] != v for k, v in actual.items()):
        raise ValueError("Evidence mismatch: " + variant)


if __name__ == "__main__":
    cli, ruvis, engine, *variants = sys.argv[1:]
    if sys.flags.optimize:
        raise RuntimeError("Assertions must be enabled")
    manifest = generate(check=True)
    out = ROOT / ("visual-" + engine)
    failures = []
    for variant in ["app", *(variants or VARIANTS)]:
        assert variant in ("app", *VARIANTS)
        record = capture(cli, ruvis, engine, variant, out)
        record.update(engine=engine, cli=sha(Path(cli).read_bytes()), sources=manifest["sources"] if variant=="app" else manifest["variants"][variant])
        (out / variant / "result.json").write_text(json.dumps(record, indent=2), encoding="utf8")
        changed = sum(f["changed"] for f in record["frames"].values())
        print(variant, record["boxes"], changed, flush=True)
        if variant in ("baseline","control") and changed:
            failures.append((variant,changed))
    if failures:
        raise ValueError(f"Non-identical control pixels: {failures}")
