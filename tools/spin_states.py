"""Compare SpinButton focus, hover and pointer press with the five-frame browser reference."""
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageChops

from evidence import digest

ACTIONS = {
    "focus": [{"key":"Tab"}],
    "arrow": [{"pointerMove":[252, 16]}],
    "hover": [{"pointerMove":[110, 24]}],
    "press": [{"pointerMove":[110, 24]}, {"press":"Amount"}],
}


def samples(image, scale):
    # Keep the edges separate from the text, radii and icon coverage.
    return {key:list(image.getpixel((x * scale, y * scale))) for key, x, y in (
        ("top", 110, 8), ("left", 24, 20), ("bottom", 110, 39),
        ("inner", 110, 38), ("editor", 110, 16), ("button", 242, 16), ("buttonTop", 250, 8), ("right", 263, 16))}


def main():
    root = Path("target/spin-states")
    builds = Path("target/spin-checks")
    reference = Path("target/spin-states-react.json")
    index = Path("target/spin-button-native.json")
    inputs = [reference, index, Path("tools/spin_states.py"),
              *[Path("tools/reference") / n for n in ("spin-states.cjs", "spin-button.jsx", "stable.cjs")]]
    native = json.loads(index.read_bytes())
    for path, expected in native["sources"].items():
        if digest(Path(path)) != expected:
            raise ValueError("Recapture SpinButton interactions first")
    web = json.loads(reference.read_bytes())
    assert web["version"] == "9.75.0"
    assert set(web["cases"]) == {f"{t}-{s}-{a}" for t in ("light","dark") for s in (1,2) for a in ACTIONS}
    report = dict(sources={p.as_posix():digest(p) for p in inputs}, cases={}, issues=[])
    for key, ref in web["cases"].items():
        theme, ratio, state = key.split("-")
        scale = int(ratio)
        path = root / (key + ".png")
        assert ref["hashes"] == [digest(path)] * 5
        original = Image.open(path).convert("RGB")
        expected = samples(original, scale)
        for engine in ("quickjs", "v8"):
            name = engine + "-" + key
            build = engine + "-" + theme + "-" + ratio
            payload = json.loads((builds / (build + "-result.json")).read_bytes())
            exe = Path(payload["executable"])
            assert digest(exe) == native["cases"][build]["binary"]
            output = root / (name + ".png")
            output.unlink(missing_ok=True)
            scenario = root / (name + ".json")
            steps = ACTIONS[state] + [{"screenshot":output.as_posix()}, {"inspect":"Amount"}]
            scenario.write_bytes(json.dumps(steps).encode())
            opts = dict(command="test", theme=theme, scale=scale, scenario=str(scenario))
            result = subprocess.run([str(exe), json.dumps(opts)], capture_output=True, timeout=45, check=True)
            data = json.loads(result.stdout)
            assert len(data["steps"]) == len(steps) and all(s["ok"] for s in data["steps"]), data
            sem = data["steps"][-1]["semantics"]
            actual = Image.open(output).convert("RGB")
            assert actual.size == original.size
            diff = ImageChops.difference(actual, original)
            diff.save(root / (name + "-diff.png"))
            pixels = sum(count for count, rgb in diff.getcolors(diff.width*diff.height) if rgb!=(0,0,0))
            if pixels:
                report["issues"].append([name,"pixels",pixels])
            observed = samples(actual, scale)
            for field in ("focused","value"):
                expected[field] = ref["styles"][field]
                observed[field] = sem[field]
            for field, value in expected.items():
                if value != observed[field]:
                    report["issues"].append([name,field,value,observed[field]])
            report["cases"][name] = dict(web=expected, native=observed, diffBounds=diff.getbbox(),
                                         image=digest(output))
    Path("target/spin-states-native.json").write_bytes((json.dumps(report, indent=2)+"\n").encode())
    print(len(report["issues"]), report["issues"][:6])
    return int(bool(report["issues"]))


if __name__ == "__main__":
    raise SystemExit(main())
