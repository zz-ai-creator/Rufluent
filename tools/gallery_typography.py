"""Compare Gallery preset metrics to the React type scale in all four profiles."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

if not __debug__:
    raise RuntimeError("Enable assertions")

NAMES = [
    "Display", "Large title", "Title 1", "Title 2", "Title 3", "Subtitle 1",
    "Subtitle 2", "Subtitle 2 stronger", "Body 2", "Body 1", "Body 1 strong",
    "Body 1 stronger", "Caption 1", "Caption 1 strong", "Caption 1 stronger",
    "Caption 2", "Caption 2 strong", "Default text",
]


def run(cli, renderer, reference):
    out = Path(tempfile.mkdtemp(dir="target/rust", prefix="gallery-type-")).resolve()
    print(out, flush=True)
    scenario = out / "scenario.json"
    steps = [{"click": "Typography"}, {"advanceMs": 32}] + [{"inspect": n} for n in NAMES]
    scenario.write_text(json.dumps(steps))
    jobs = [dict(id=f"{theme}-{scale}", theme=theme, scale=scale, scenario=str(scenario), motion="reduce")
            for theme in ("light", "dark") for scale in (1, 2)]
    matrix = out / "matrix.json"
    matrix.write_text(json.dumps(jobs))
    proc = subprocess.run([cli, "test", "-p", "rufluent-gallery", "--engine", "native",
                           "--ruvis-path", renderer, "--matrix", matrix, "--json"], capture_output=True)
    (out / "trace.json").write_bytes(proc.stdout)
    data = json.loads(proc.stdout)
    assert not proc.returncode and data["ok"], str(data.get("diagnostics"))[:300]
    report = compare(data, reference)
    report["cli"] = hashlib.sha256(cli.read_bytes()).hexdigest()
    (out / "report.json").write_text(json.dumps(report, indent=2))
    print(len(report["issues"]), "differences")
    return int(bool(report["issues"]))


def compare(data, reference):
    report = {"cases": {}, "issues": []}
    profiles = ["light-1", "light-2", "dark-1", "dark-2"]
    for profile, case in zip(profiles, data["cases"], strict=True):
        web = json.loads((reference / (profile+".json")).read_bytes())
        png = (reference / (profile+".png")).read_bytes()
        assert web["version"] == "9.75.0" and web["frames"] == [hashlib.sha256(png).hexdigest()] * 5
        rows = {r["label"].lower(): r for r in web["rows"]}
        assert len(rows) == len(NAMES) == len(web["rows"])
        result = case["result"]
        assert case["id"] == profile and case["exitCode"] == 0 and result["ok"]
        assert result["behavior"] == "rust" and not result["requiresVm"]
        assert all(step["ok"] for step in result["steps"])
        boxes = report["cases"][profile] = {}
        for name, step in zip(NAMES, result["steps"][2:], strict=True):
            assert step["action"] == "inspect" and step["label"] == name
            ref = rows.pop("text" if name == "Default text" else name.lower().replace(" ", ""))
            for prop in ("fontSize", "fontWeight", "lineHeight"):
                actual = step["style"].get(prop)
                if actual != ref[prop]:
                    report["issues"].append([profile, name, prop, actual, ref[prop]])
            box = step["layoutBounds"]
            x, y, w, h = [box[k] for k in ("x", "y", "width", "height")]
            if abs(h-ref["height"]) > 1 or not (0 < w <= 880-x and 0 < h <= 640-y and min(x,y) >= 0):
                report["issues"].append([profile, name, "bounds", box])
            for other, (left, top, right, bottom) in boxes.items():
                if max(x,left) < min(x+w,right) and max(y,top) < min(y+h,bottom):
                    report["issues"].append([profile, name, "overlap", other])
            boxes[name] = [x, y, x+w, y+h]
        assert not rows
    return report


if __name__ == "__main__":
    sys.exit(run(*map(Path, sys.argv[1:])))
