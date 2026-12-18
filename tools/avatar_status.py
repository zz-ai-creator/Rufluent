"""Compare avatar photo, RTL badge placement and keyboard toggling to Chrome."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from PIL import Image, ImageChops

from evidence import digest
from avatar_badge_report import stable_case, verify_reference


def check(cli, renderer, engine, key):
    app = Path("examples/avatar")
    out = Path("target/avatar-status-" + engine)
    out.mkdir(parents=True, exist_ok=True)
    web = Path("target/avatar-status-web")
    gate = json.loads((web / "stability.json").read_bytes())
    stable = stable_case(gate["cases"][key])
    if gate["ok"]:
        verify_reference(web)
        assert stable
    else:
        # Preserve the shared interaction contract even when one scale is unstable.
        rounds = [web / gate["batch"] / str(i) for i in range(3)]
        contracts = [[(r["names"], r["boxes"], r["state"]) for r in
                      json.loads((folder / "reference.json").read_bytes())["cases"][key]]
                     for folder in rounds]
        assert contracts[0] == contracts[1] == contracts[2]
        for folder in rounds:
            records = json.loads((folder / "reference.json").read_bytes())["cases"][key]
            for item in records:
                path = folder / (key + "-" + item["state"] + ".png")
                assert item["hashes"] == [digest(path)] * 5
        web = rounds[0]
    report = json.loads((web / "reference.json").read_bytes())
    assert report["version"] == "9.75.0"
    states = report["cases"][key]
    assert [s["state"] for s in states] == ["on", "off", "restored"]
    manifest = out / "Cargo.toml"
    manifest.write_bytes((app / "Cargo.toml").read_bytes().replace(b"App.ruvue", b"BadgeInteraction.ruvue"))
    for name in ("lib.rs", "BadgeInteraction.ruvue"):
        shutil.copyfile(app / name, out / name)
    shutil.copytree(app / "assets", out / "assets", dirs_exist_ok=True)
    theme, scale = key.split("-")
    steps = []
    paths = []
    for state in states:
        path = out / (key + "-" + state["state"] + ".png")
        reference = web / path.name
        assert state["hashes"] == [digest(reference)] * 5
        paths.append((reference, path))
        steps.extend({"inspect": name} for name in state["names"])
        steps.append({"screenshot": path.as_posix()})
        if state["state"] == "on":
            steps.append({"key": "Tab"})
        steps.append({"assertFocused": "Toggle status"})
        if state["state"] != "restored":
            steps.append({"key": "Enter"})
    steps.extend([{"key": "Tab"}, {"assertFocused": "After"}])
    scenario = out / (key + "-steps.json")
    scenario.write_bytes(json.dumps(steps).encode())
    cmd = [cli, "test", "--manifest-path", str(manifest), "--engine", engine,
           "--ruvis-path", renderer, "--theme", theme, "--scale", scale,
           "--scenario", str(scenario), "--json"]
    result = subprocess.run(cmd, capture_output=True, timeout=120)
    (out / (key + ".json")).write_bytes(result.stdout)
    data = json.loads(result.stdout)
    if result.returncode or not data["ok"] or data["diagnostics"] or data["engine"] != engine:
        raise ValueError(data["diagnostics"])
    trace = data["steps"]
    assert len(trace) == len(steps) and all(s["ok"] for s in trace)
    inspected = iter(s for s, cmd in zip(trace, steps, strict=True) if "inspect" in cmd)
    issues = [] if stable else [["reference", "unstable", gate["batch"]]]
    frames = []
    for state, (reference, path) in zip(states, paths, strict=True):
        actual = Image.open(path).convert("RGB")
        assert actual.size == (224*int(scale), 176*int(scale))
        if stable:
            expected = Image.open(reference).convert("RGB")
            assert actual.size == expected.size
        frames.append(actual)
        for name, boxes in zip(state["names"], state["boxes"], strict=True):
            item = next(inspected)
            sem = item["semantics"]
            assert sem["role"] == "Image" and not sem["accessibilityHidden"] and not sem["focused"]
            if item["bounds"] != boxes["avatar"]:
                issues.append([state["state"], name, "geometry", item["bounds"], boxes["avatar"]])
            if stable and boxes["badge"]:
                box = boxes["badge"]
                point = tuple(round((box[k] + box[d]/2)*int(scale)) for k, d in (("x","width"), ("y","height")))
                if actual.getpixel(point) != expected.getpixel(point):
                    issues.append([state["state"], name, "center", actual.getpixel(point), expected.getpixel(point)])
        # Only the avatar row belongs to this comparison. The native buttons drive traversal.
        row = (0, 0, actual.width, 112*int(scale))
        if not stable:
            continue
        delta = ImageChops.difference(expected.crop(row), actual.crop(row))
        if delta.getbbox():
            issues.append([state["state"], "row", delta.getbbox()])
    photo = tuple(n*int(scale) for n in (112, 0, 224, 112))
    assert ImageChops.difference(frames[0].crop(photo), frames[1].crop(photo)).getbbox()
    assert not ImageChops.difference(frames[0].crop(row), frames[2].crop(row)).getbbox()
    (out / (key + "-issues.json")).write_bytes(json.dumps(issues).encode())
    print(engine, key, len(trace), issues)
    return bool(issues)


if __name__ == "__main__":
    sys.exit(check(*sys.argv[1:]))
