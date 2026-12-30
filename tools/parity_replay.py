"""Replay an indexed set of frozen comparisons on one local host pair."""
import argparse
import os
import json
import ruvis_pin
from pathlib import Path
import subprocess
import sys
import tempfile

from context_suite import ROOT, OUTPUT, baseline, digest, run


# Ordered capture arguments include the separate accessibility and pointer clocks.
CASES = {
    "images": ((), 1),
    "avatar_groups": (("--local-dir",), 1),
    "skeletons": ((), 1),
    "swatches": (("--sizes",), 1),
    "nav_providers": ((), 1),
    "teaching": (("--brand",), 1),
    "popovers": (("--arrows",), 1),
    "spins": ((), 2),
    "spin_hold": ((), 2),
    "menu_motion": (("--popover",), 1),
}


# Additional spin diagnostics are independent of the original ten comparisons.
SPIN_SUPPLEMENT = {
    "spin_units": ((), 1),
    "spin_feedback": ((), 1),
    "spin_feedback_pressed": (("--pressed",), 1),
    "spin_feedback_keyboard": (("--keyboard",), 1),
    "spin_edit": ((), 1),
    "spin_edit_formatted": (("--formatted",), 1),
    "spin_edit_decimals": (("--ax-decimals",), 1),
    "spin_empty": ((), 1),
    "spin_empty_pointer": (("--pointer",), 1),
    "spin_empty_editing": (("--editing",), 1),
    "spin_pointer": ((), 1),
    "spin_limit": ((), 1),
    "spin_limit_leave": (("--leave-first",), 1),
    "spin_cancel": ((), 0),
}


IME_SUPPLEMENT = {
    "editing_keys": ((), 1),
    "combobox_ime": ((), 1),
    "combobox_ime_replace": (("--replace",), 1),
}


IME_EVENTS = {
    "combobox_ime_detail": (("--detail",), 1),
    "combobox_ime_replace_detail": (("--replace", "--detail"), 1),
    "ime_feedback": ((), 1),
}


MOTION_SUPPLEMENT = {
    "message_motion": (("--extended",), 1),
    "drawer_motion": ((), 1),
    "dialog_motion": ((), 1),
    "menus": (("--switch-motion",), 1),
}


def message_regions(removed):
    body = "fui-MessageBarBody"
    base = ["svg", body, "fui-MessageBarTitle"]
    actions = base + ["fui-MessageBarActions", "button"]
    parts = actions + base + actions + ["button"] + ([] if removed else actions) + [body]
    sizes = {"Sync": 4, "Connected": 4, "Storage": 4, "last": 4}
    if not removed:
        sizes["Offline"] = 4
    for n, part in enumerate(parts):
        sizes[f"{n}-{part}+0"] = 2
        if part == "button":
            sizes[f"{n}-{part}+4"] = 2
    return sizes


def check_motion(name, key, data):
    if name == "message_motion":
        end = 1 if "-reduce-" in key else 250
        early = [0] if end == 1 else [0, 100]
        full = [0, 1] if end == 1 else [0, 50, 100, 125, 150, 200, 250]
        enter = full if key.endswith("-both") else [None]
        expected = [(stage, ms) for stage, times in [
            ("initial", [None]), ("interrupt", early), ("resume", enter),
            ("exit", full), ("add", enter),
        ] for ms in times]
        if not isinstance(data, list) or len(data) != len(expected):
            raise ValueError(f"Incomplete motion timeline for {key}")
        for row, (stage, ms) in zip(data, expected, strict=True):
            removed = stage == "exit" and ms == end
            labels = {"Sync", "Connected", "Storage", ""}
            if not removed:
                labels.add("Offline")
            regions = message_regions(removed)
            if (not isinstance(row, dict) or row.get("phase") != stage or "ms" not in row
                    or row["ms"] != ms or not isinstance(row.get("ids"), dict)
                    or set(row["ids"]) != labels or not isinstance(row.get("rows"), dict)
                    or row["rows"].keys() != regions.keys()
                    or any(not isinstance(row["rows"][k], list) or len(row["rows"][k]) != size
                           for k, size in regions.items())):
                raise ValueError(f"Incomplete motion sample for {key}/{stage}/{ms}")
        return
    if not isinstance(data, dict):
        raise ValueError(f"Missing motion data for {key}")
    if name == "menus":
        names = {"rest", "tab", "open"}
        names.update(f"{phase}{ms}" for phase in ("off", "on") for ms in range(0, 201, 50))
        if (data.get("steps") != 120 or data.get("boxes") != 79
                or not isinstance(data.get("regions"), dict) or set(data["regions"]) != names
                or any(not v for v in data["regions"].values())):
            raise ValueError(f"Incomplete switch animation for {key}")
        return
    reduced = key.endswith("-reduce")
    steps = {"drawer_motion": (36, 18), "dialog_motion": (61, 25)}
    times = [0, 1] if reduced else [0, 50, 125, 200, 250]
    shots = {f"{key}-{stage}-{ms}.png" for stage in ("enter", "exit", "reopen") for ms in times}
    if (data.get("steps") != steps[name][reduced] or not isinstance(data.get("frames"), dict)
            or set(data["frames"]) != shots or any(not v for v in data["frames"].values())):
        raise ValueError(f"Incomplete surface animation for {key}")


# Minimum observations in each frozen scenario. Extra observations are
# allowed, but a report with the right case IDs and missing rows is incomplete.
MIN_ROWS = {
    "images": 13, "skeletons": 12, "spin_units": 22,
    "spin_feedback": 14, "spin_feedback_pressed": 24, "spin_feedback_keyboard": 16,
    "spin_empty": 25, "spin_empty_pointer": 16, "spin_empty_editing": 20,
    "spin_limit": 3, "spin_limit_leave": 3, "spin_cancel": 2,
}
MIN_FIELDS = {
    "avatar_groups": dict(steps=23, boxes=294, frames=6),
    "swatches": dict(steps=87, boxes=176, frames=22),
    "nav_providers": dict(steps=79, boxes=126, frames=20),
    "teaching": dict(steps=63, boxes=148, frames=16),
    "spins": dict(steps=430, regions=13, pointer=4, accessibility=13),
    "spin_hold": dict(steps=144, inspected=56, histories=2),
    "spin_edit": dict(steps=39, samples=17),
    "spin_edit_formatted": dict(steps=59, samples=24),
    "spin_edit_decimals": dict(steps=41, samples=14),
}


def check_observations(name, key, data):
    if name in MOTION_SUPPLEMENT:
        return check_motion(name, key, data)
    if name in IME_EVENTS:
        if not isinstance(data, list) or not data:
            raise ValueError(f"No IME observations for {name}/{key}")
        if name == "ime_feedback":
            fields = {"focus", "display", "events", "models", "requests"}
            if len(data) != 5 or any(not isinstance(row, dict) or set(row) != fields
                                    or not isinstance(row["events"], list) for row in data):
                raise ValueError(f"Missing feedback stages for {key}")
        elif any(not isinstance(row, list) or len(row) != 8 for row in data):
            raise ValueError(f"Incomplete event payload for {key}")
        return
    if name in IME_SUPPLEMENT:
        if name == "editing_keys":
            if (not isinstance(data, list) or len(data) != 2
                    or any(not isinstance(row, dict) or len(row.get("events", [])) != 12
                           or len(row.get("preedit", [])) != 2 for row in data)):
                raise ValueError(f"Incomplete keyboard delivery for {key}")
        elif (not isinstance(data, list) or len(data) != 4
              or any(not isinstance(row, dict) or set(row) != {"display", "expanded", "focused", "history"}
                     for row in data)):
            raise ValueError(f"Incomplete composition stages for {name}/{key}")
        return
    minimum = MIN_ROWS.get(name)
    if name == "spin_pointer":
        minimum = (5, 4, 3, 4, 3)[int(key)]
    if name == "popovers":
        minimum = (4, 4, 10, 10, 10, 10, 4, 9, 4, 9, 4, 10, 4)[int(key.rsplit("-", 1)[1])]
    if minimum is not None:
        if not isinstance(data, dict if name == "popovers" else list) or len(data) < minimum:
            raise ValueError(f"Missing observations for {name}/{key}")
        return

    if name == "menu_motion":
        limits = dict(steps=28, frames=6) if key.endswith("-reduce") else dict(steps=76, frames=18)
    else:
        limits = MIN_FIELDS[name]
    if not isinstance(data, dict):
        raise ValueError(f"Missing summary for {name}/{key}")
    for field, count in limits.items():
        value = data.get(field)
        if field not in ("steps", "boxes", "inspected"):
            value = len(value) if isinstance(value, (list, dict)) else None
        if type(value) is not int or value < count:
            raise ValueError(f"Incomplete {field} for {name}/{key}")


def validate_coverage(name, result):
    shape = name.removesuffix("_detail") if name in IME_EVENTS else name
    suffixes = {
        "ime_feedback": ["-Name", "-Rejected", "-Memo"],
        "combobox_ime": ["-ArrowRight", "-ArrowDown", "-Enter", "-Escape"],
        "combobox_ime_replace": ["-caretCommit", "-caretCancel", "-rangeCommit", "-rangeCancel"],
        "images": ["-L", "-LE", "-LEL"],
        "skeletons": [f"-no-preference-{ms}" for ms in (0, 250, 500, 750, 1500, 2250, 3000)]
                     + ["-reduce-1", "-reduce-3000"],
        "popovers": [f"-{frame}" for frame in range(13)],
        "menu_motion": ["-no-preference", "-reduce"],
        "dialog_motion": ["-no-preference", "-reduce"],
        "drawer_motion": ["-no-preference", "-reduce"],
        "message_motion": [f"-{preference}-{mode}" for preference in ("no-preference", "reduce")
                           for mode in ("exit-only", "both")],
    }.get(shape, [""])
    expected = {f"{theme}-{scale}{suffix}" for theme in ("light", "dark")
                for scale in (1, 2) for suffix in suffixes}
    if name == "spin_pointer":
        expected = {str(i) for i in range(5)}
    elif name in ("spin_limit", "spin_limit_leave"):
        expected = {"150", "600"}
        if name == "spin_limit_leave":
            expected.add("1200")
    elif name == "spin_cancel":
        expected = {f"{kind}-{ms}" for kind in ("blur", "cancel") for ms in (150, 600)}
    if (not isinstance(result, dict) or not isinstance(result.get("cases"), dict)
            or set(result["cases"]) != expected or not isinstance(result.get("issues"), list)):
        raise ValueError(f"Unexpected case coverage or issue format for {name}")
    for key, data in result["cases"].items():
        check_observations(name, key, data)


def make_index(directories, cases=CASES):
    count = sum(n for _, n in cases.values())
    if len(directories) != count:
        raise ValueError(f"Expected {count} recording folders in documented order")
    paths = iter(directories)
    specs = {}
    for name, (flags, count) in cases.items():
        references = {}
        for _ in range(count):
            path = next(paths).resolve(strict=True)
            if path.parent != OUTPUT.resolve() or not path.is_dir() or path.name in references:
                raise ValueError(f"Invalid recording folder {path}")
            references[path.name] = baseline(path)
        specs[name] = dict(flags=list(flags), references=references)
    return specs


def host(cli, renderer):
    return {"cli": digest(cli), "renderer": str(renderer),
            "revision": ruvis_pin.check_renderer(renderer)["revision"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cli", type=Path)
    parser.add_argument("renderer", type=Path)
    parser.add_argument("index", type=Path)
    suite = parser.add_mutually_exclusive_group()
    suite.add_argument("--motion-supplement", action="store_true", help="Replay message, drawer, dialog and menu switch motion")
    suite.add_argument("--ime-events", action="store_true", help="Run editing traces and controlled feedback")
    suite.add_argument("--ime-supplement", action="store_true", help="Run the separate IME checks")
    suite.add_argument("--spin-supplement", action="store_true", help="Run the separate SpinButton checks")
    parser.add_argument("--recordings", nargs="+", type=Path,
                        help="Create a new index before replay. Supply the folders in documented order.")
    args = parser.parse_args()
    cases = SPIN_SUPPLEMENT if args.spin_supplement else CASES
    if args.ime_supplement:
        cases = IME_SUPPLEMENT
    if args.ime_events:
        cases = IME_EVENTS
    if args.motion_supplement:
        cases = MOTION_SUPPLEMENT
    if args.recordings:
        if args.index.resolve().parent != OUTPUT.resolve():
            parser.error("Write new indexes directly under target/rust")
        pinned = make_index(args.recordings, cases)
        with args.index.open("x", encoding="utf-8") as index:
            json.dump(pinned, index, indent=2)
    cli = args.cli.resolve(strict=True)
    renderer = ruvis_pin.renderer_path(args.renderer)
    os.environ.update(ruvis_pin.environment(renderer))
    specs = json.loads(args.index.read_bytes())
    output = Path(tempfile.mkdtemp(dir=OUTPUT, prefix="parity-replay-"))
    print(output, flush=True)
    identity = host(cli, renderer)
    report = dict(host=identity, index=digest(args.index), cases={}, failed_checks=0, incomplete=[])
    if set(specs) != set(cases):
        parser.error("Expected the full set of tracked comparisons")
    report["pending"] = list(specs)
    for name, spec in specs.items():
        flags, count = cases[name]
        if spec["flags"] != list(flags) or len(spec["references"]) != count:
            parser.error(f"Incorrect replay arguments for {name}")
        row = report["cases"][name] = {}
        try:
            folders = []
            for folder, hashes in spec["references"].items():
                path = (OUTPUT / folder).resolve(strict=True)
                if path.parent != OUTPUT.resolve() or baseline(path) != hashes:
                    raise ValueError(f"Changed reference {folder}")
                folders.append(path)
            if host(cli, renderer) != identity:
                raise ValueError("Host changed")
            log = output / (name + ".log")
            tool = "combobox_ime" if name.startswith("combobox_ime_") else name
            if args.spin_supplement:
                tool = "_".join(name.split("_")[:2])
            code = run([sys.executable, "-B", f"tools/{tool}.py", cli, renderer,
                        *folders, *spec["flags"]], ROOT, log)
            row["exit"] = code
            location = Path(log.read_text(encoding="utf-8").splitlines()[0])
            if location.resolve().parent != OUTPUT.resolve():
                raise ValueError("Missing result directory")
            path = location / "report.json"
            result = json.loads(path.read_bytes())
            validate_coverage(name, result)
            if digest(args.index) != report["index"]:
                raise ValueError("Replay index changed during comparison")
            for folder, hashes in zip(folders, spec["references"].values(), strict=True):
                if baseline(folder) != hashes:
                    raise ValueError(f"Reference changed during comparison: {folder.name}")
            if (code != int(bool(result["issues"])) or host(cli, renderer) != identity
                    or "Traceback (most recent call last)" in log.read_text(encoding="utf-8")):
                raise ValueError("Incomplete comparison or host changed")
            if result.get("cli", "").lower() != identity["cli"].lower():
                raise ValueError("Checker reported a different CLI")
            traces = sorted(location.glob("*trace.json"), key=lambda f: f.stat().st_mtime_ns)
            if not traces:
                raise ValueError("No native traces to verify")
            pins = {}
            for trace in traces:
                receipt = trace.with_suffix(".pin.json")
                if receipt.exists():
                    ruvis_pin.check_record(receipt, trace)
                else:
                    ruvis_pin.record_hosts(json.loads(trace.read_bytes()), renderer, os.environ, receipt, trace)
                pins[trace.name] = digest(receipt)
            row.update(pins=pins, report=str(path), count=len(result["issues"]), samples=len(result["cases"]),
                       reportSha256=digest(path))
            report["failed_checks"] += row["count"]
        except (OSError, ValueError, IndexError, KeyError, subprocess.CalledProcessError) as error:
            report["incomplete"].append(name)
            row["error"] = str(error)
        print(name, row.get("error", row.get("count")), flush=True)
        report["pending"].remove(name)
        partial = output / "report.tmp"
        partial.write_text(json.dumps(report, indent=2), encoding="utf-8")
        partial.replace(output / "report.json")
    return 2 if report["incomplete"] else int(bool(report["failed_checks"]))


if __name__ == "__main__":
    sys.exit(main())
