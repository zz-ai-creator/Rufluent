"""Combine only complete, matching native diagnostic runs."""
import json
import sys
from pathlib import Path

from performance_visual import verify_saved
from performance_fixtures import ROOT, VARIANTS, generate

manifest = generate(check=True)
engine = sys.argv[1]
out = ROOT / ("visual-" + engine)
summary = {}
failures = []
for variant in ("app", *VARIANTS):
    record = json.loads((out / variant / "result.json").read_bytes())
    expected = manifest["sources"] if variant == "app" else manifest["variants"][variant]
    if record["sources"] != expected or record["engine"] != engine or record["boxes"] != 103:
        raise ValueError("Stale or incomplete " + variant)
    verify_saved(out, variant, engine, record)
    frames = record["frames"]
    if variant == "app":
        reference, cli = frames, record["cli"]
    if record["cli"] != cli or list(frames) != list(reference) or len(frames) != 10:
        raise ValueError("Different capture configuration")
    for key, frame in frames.items():
        equal = frame["rgb"] == reference[key]["rgb"]
        if equal != (frame["changed"] == 0):
            raise ValueError((variant, key))
        if variant in ("baseline", "control") and not equal:
            failures.append(dict(variant=variant,frame=key,changed=frame["changed"]))
    summary[variant] = [f["changed"] for f in frames.values()]
    print(variant, sum(summary[variant]))
report = dict(engine=engine, cli=cli, inputs=manifest, boxesPerRun=103, reference=reference,
              changedPixelsByFrame=summary,ok=not failures,failures=failures)
target = ROOT / f"performance-geometry-{engine}.json"
target.write_bytes((json.dumps(report, indent=2) + "\n").encode())
if failures:
    raise ValueError(f"Non-identical control frames: {failures}")
