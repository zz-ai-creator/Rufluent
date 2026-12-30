"""Check Gallery's shared Hours model in four profiles with one native matrix.

From the project root use python -B tools/gallery_hours.py CLI RUVIS_PATH
or python -B tools/gallery_hours.py --recheck target/rust/gallery-hours-...
One screenshot supplies all three regions. These comparisons test native transitions.
Exit 1 retains discrepancies, including stale accessibility values after Escape.
Exit 2 indicates an invalid or incomplete run.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile

from PIL import Image, ImageChops
import ruvis_pin


PROFILES = ("light-1", "light-2", "dark-1", "dark-2")
HOURS, SLIDER = "Hours", "Adjust hours"
# Display, committed value, focus. A draft must not propagate to the slider.
EXPECTED = {
    "start": ("0", 0, HOURS),
    "draft": ("3.5", 0, HOURS),
    "enter": ("3.5", 3.5, HOURS),
    "fromEnter": ("3.5", 3.5, SLIDER),
    "slider": ("3.75", 3.75, SLIDER),
    "draftBlur": ("3.5", 3.75, HOURS),
    "fromBlur": ("3.5", 3.5, SLIDER),
    "pending": ("7", 3.5, HOURS),
    "escaped": ("3.5", 3.5, HOURS),
    "fromEscape": ("3.5", 3.5, SLIDER),
    "stepBack": ("3.25", 3.25, SLIDER),
    "restored": ("3.5", 3.5, SLIDER),
    "limit": ("3.5", 3.5, "Limit"),
    "reviewers": ("3.5", 3.5, "Review team size"),
}


def scenario(folder):
    steps = [{"click": "Numbers"}, {"assertVisible": "Numeric input"}, {"focus": HOURS}]
    states = {}

    def snapshot(name, image=False):
        states[name] = len(steps)
        steps.append({"tree": True})
        if image:
            steps.append({"screenshot": str(folder / (name + ".png"))})

    def key(name):
        steps.append({"key": name})

    def edit(text):
        key("Control+a")
        steps.append({"type": text})

    snapshot("start")
    edit("3.5")
    snapshot("draft", True)
    key("Enter")
    snapshot("enter", True)
    key("Tab")
    snapshot("fromEnter", True)
    key("ArrowRight")
    snapshot("slider", True)
    steps.append({"focus": HOURS})
    edit("3.5")
    snapshot("draftBlur")
    key("Tab")
    snapshot("fromBlur", True)
    steps.append({"focus": HOURS})
    edit("7")
    snapshot("pending")
    key("Escape")
    snapshot("escaped", True)
    key("Tab")
    snapshot("fromEscape", True)
    key("ArrowLeft")
    snapshot("stepBack")
    key("ArrowRight")
    snapshot("restored", True)
    key("Tab")
    snapshot("limit")
    key("Tab")
    snapshot("reviewers")
    assert list(states) == list(EXPECTED)
    return steps, states


def lookup(elements, role, label):
    node, = [n for n in elements if n["role"] == role and n["label"] == label]
    return node


def read_state(tree):
    nodes = tree["elements"]
    spin = lookup(nodes, "SpinButton", HOURS)
    slider = lookup(nodes, "Slider", SLIDER)
    limit = lookup(nodes, "SpinButton", "Limit")
    team = lookup(nodes, "SpinButton", "Review team size")
    model, = [n for n in nodes if (n.get("text") or "").startswith("Planned hours: ")]
    focused, = [n for n in nodes if n.get("focused")]
    buttons = [n for n in nodes if n["role"] == "Button" and n["label"] in
               ("Increment value", "Decrement value")]
    return dict(
        buttons={b["label"]: b["disabled"] for b in buttons},
        ids=[n["id"] for n in (spin, slider, model, limit, team)],
        display=spin["value"], selectionDisplay=spin["selection"]["display"],
        raw=spin["ariaValueNow"], number=spin["valueNow"],
        accessibleText=spin["accessibleValueText"], accessibleNumber=spin["accessibleValueNow"],
        slider=slider["valueNow"], model=model["text"], focus=focused["label"],
        ranges=[[n["valueMin"], n["valueMax"]] for n in (spin, slider)],
        limit=[limit["readOnly"], limit["value"], limit["valueNow"]],
        team=[team["value"], team["valueNow"]],
    )


def regions(tree, scale):
    nodes = tree["elements"]
    box = lookup(nodes, "SpinButton", HOURS)["layoutBounds"]
    slider = lookup(nodes, "Slider", SLIDER)["layoutBounds"]
    model, = [n["layoutBounds"] for n in nodes if (n.get("text") or "").startswith("Planned hours: ")]
    # Include the step buttons on the same row as the editor.
    spin = dict(box, x=slider["x"], width=slider["width"])
    for name, b in (("spin", spin), ("slider", slider), ("model", model)):
        x, y = b["x"], b["y"]
        yield name, (math.floor((x - 4) * scale), math.floor((y - 4) * scale),
                     math.ceil((x + b["width"] + 4) * scale), math.ceil((y + b["height"] + 4) * scale))


def compare(left, right, bounds):
    diff = ImageChops.difference(left, right)
    r, g, b = diff.split()
    worst = ImageChops.lighter(ImageChops.lighter(r, g), b)
    metrics = {}
    for name, rect in bounds.items():
        crop = worst.crop(rect)
        counts = crop.histogram()
        metrics[name] = dict(box=list(rect), peak=crop.getextrema()[1],
                             changed=sum(counts[1:]), over8=sum(counts[9:]))
    return metrics


def check_profile(folder, scale, result):
    actions, states = scenario(folder)
    assert read(folder / "hours.json") == actions
    assert result.get("ok", True) and not result.get("diagnostics")
    for action, step in zip(actions, result["steps"], strict=True):
        assert step["action"] == next(iter(action)) and step["ok"], step["action"]

    observations, pictures, issues, accessibility = {}, {}, [], []
    for name, index in states.items():
        tree = result["steps"][index]
        assert (tree["width"], tree["height"], tree["scale"]) == (880, 640, scale)
        actual = observations[name] = read_state(tree)
        text, value, focus = EXPECTED[name]
        expected = dict(
            buttons={"Increment value": value == 8, "Decrement value": value == 0},
            ids=observations["start"]["ids"], display=text, selectionDisplay=text,
            accessibleText=text,
            slider=value, model=f"Planned hours: {value}", focus=focus,
            ranges=[[0, 8], [0, 8]], limit=[True, "8", 8], team=["Pending", None],
        )
        # Fluent and Rufluent can both retain a discarded draft in aria-valuenow.
        # Keep the inconsistency even when both renderers agree.
        numeric = {k: actual[k] for k in ("raw", "number", "accessibleNumber")}
        if numeric != dict(raw=text, number=float(text), accessibleNumber=float(text)):
            accessibility.append(dict(state=name, expected=text, actual=numeric))
        for field, wanted in expected.items():
            if actual[field] != wanted:
                issues.append([name, field, actual[field], wanted])
        if index + 1 < len(actions) and "screenshot" in actions[index + 1]:
            with Image.open(folder / (name + ".png")) as picture:
                assert picture.size == (880 * scale, 640 * scale)
                pictures[name] = picture.convert("RGB")

    # Each image is decoded once. The comparison boxes include the focus margin.
    reference = "fromEnter"
    bounds = dict(regions(result["steps"][states[reference]], scale))
    for rect in bounds.values():
        x0, y0, x1, y1 = rect
        assert 0 <= x0 < x1 <= 880 * scale and 0 <= y0 < y1 <= 640 * scale
    comparisons = {}
    # Draft and Enter have the same text, but the decrement button becomes enabled.
    pairs = [
        (reference, "fromBlur", False), (reference, "fromEscape", False),
        (reference, "restored", False), ("enter", "escaped", False),
        (reference, "slider", True), ("draft", "enter", True),
    ]
    for left, right, should_change in pairs:
        metrics = compare(pictures[left], pictures[right], bounds)
        comparisons[f"{left}-{right}"] = metrics
        for key, row in metrics.items():
            if (row["changed"] > 0) != should_change:
                issues.append([left, right, key, row, "change" if should_change else "identical"])
    return dict(observations=observations, comparisons=comparisons,
                accessibility=accessibility, issues=issues)


def read(path):
    return json.loads(path.read_bytes())


def save(path, value):
    with path.open("x", encoding="utf-8") as out:
        json.dump(value, out, indent=2, ensure_ascii=False)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def matrix(folder, create):
    rows = []
    for profile in PROFILES:
        target = folder / profile
        theme, scale = profile.split("-")
        path = target / "hours.json"
        if create:
            target.mkdir()
            save(path, scenario(target)[0])
        rows.append(dict(id=profile, theme=theme, scale=int(scale), scenario=str(path)))
    return rows


def verify(folder, *, capture=None):
    plan = matrix(folder, False)
    assert read(folder / "matrix.json") == plan
    raw = read(folder / "trace.json")
    assert raw["ok"] and len(raw["cases"]) == len(PROFILES)
    reports = {}
    for job, case in zip(plan, raw["cases"], strict=True):
        profile = job["id"]
        assert case["id"] == profile and case["exitCode"] == 0
        assert case["result"]["ok"] and case["result"]["engine"] == "native"
        reports[profile] = check_profile(folder / profile, job["scale"], case["result"])
    pins = [folder / "matrix.json", folder / "trace.json"]
    receipt = folder / "trace.pin.json"
    if capture is not None:
        renderer, env = capture
        ruvis_pin.record_hosts(raw, renderer, env, receipt, folder / "trace.json")
    if receipt.exists():
        ruvis_pin.check_record(receipt, folder / "trace.json")
        pins.append(receipt)
    for profile in PROFILES:
        path = folder / profile
        pins.append(path / "hours.json")
        pins.extend(sorted(path.glob("*.png")))
    return dict(profiles=reports, inputs={p.relative_to(folder).as_posix(): digest(p) for p in pins})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cli", nargs="?", type=Path)
    parser.add_argument("renderer", nargs="?", type=Path)
    parser.add_argument("--recheck", type=Path)
    args = parser.parse_args()
    if args.recheck:
        if args.cli or args.renderer:
            parser.error("Use --recheck alone")
        folder = args.recheck.resolve()
        result = verify(folder)
        assert result == read(folder / "report.json"), "Results or inputs changed"
    else:
        if not args.cli or not args.renderer:
            parser.error("Specify both CLI and RUVIS_PATH")
        target = Path("target/rust")
        target.mkdir(parents=True, exist_ok=True)
        folder = Path(tempfile.mkdtemp(prefix="gallery-hours-", dir=target)).resolve()
        print(folder, flush=True)
        jobs = folder / "matrix.json"
        save(jobs, matrix(folder, True))
        cmd = [args.cli, "test", "-p", "rufluent-gallery", "--engine", "native",
               *ruvis_pin.renderer_args(args.renderer), "--matrix", jobs, "--json"]
        env = ruvis_pin.environment(args.renderer)
        with (folder / "trace.json").open("xb") as out, (folder / "stderr").open("xb") as err:
            # Capturing a development view here would duplicate it for each profile.
            env.pop("RUVUE_CAPTURE_OFFLINE", None)
            subprocess.run(cmd, stdout=out, stderr=err, check=True, env=env)
        result = verify(folder, capture=(args.renderer, env))
        save(folder / "report.json", result)
    profiles = result["profiles"]
    failures = {k: v["issues"] for k, v in profiles.items() if v["issues"]}
    stale = {k: [x["state"] for x in v["accessibility"]] for k, v in profiles.items() if v["accessibility"]}
    print(json.dumps(dict(profiles=len(profiles), states=len(profiles) * len(EXPECTED),
                          failures=failures, accessibility=stale)))
    return int(bool(failures or stale))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    try:
        sys.exit(main())
    except (AssertionError, KeyError, OSError, ValueError, TypeError, subprocess.CalledProcessError) as error:
        print(f"Incomplete Gallery verification {error!r}", file=sys.stderr)
        sys.exit(2)
