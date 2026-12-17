"""Compare before/after/after/before registration runs, retaining every failed action."""
import argparse
import json
from pathlib import Path
import sys

from desktop_report import MATRIX, REQUIRED, review
from evidence import digest

ORDER = ("beforeLaunch","afterLaunch","afterLaunch","beforeLaunch")


def compare(directories):
    runs = []
    baseline = None
    for folder, expected in zip(directories, ORDER, strict=True):
        manifest = json.loads((folder / "manifest.json").read_bytes())
        if manifest["listener"] != expected:
            raise ValueError("Incorrect registration sequence")
        configuration = {k:manifest[k] for k in ("host","revision","sources","binaries")}
        if baseline is None:
            baseline = configuration
        if configuration != baseline or set(configuration["binaries"]) != set(MATRIX):
            raise ValueError("Different workload or engine builds")
        cases = {}
        for name in MATRIX:
            path = folder / (name+".json")
            data = json.loads(path.read_bytes())
            verdict = review(name,data,manifest)
            result = data["results"]
            if result.get("keyHoldMs") != 80:
                raise ValueError("Different key timing")
            cases[name] = dict(summary=verdict,results=result,notifications=data["notifications"],
                               recordSha256=digest(path),probe=data["probe"],launcher=data["launcher"])
        runs.append(dict(listener=expected,cases=cases))
    return dict(configuration=baseline,runs=runs)


def validate(report):
    """Recompute decisions without requiring the local capture directory."""
    config = report["configuration"]
    if set(config["binaries"]) != set(MATRIX) or len(set(config["binaries"].values())) != 4:
        raise ValueError("Expected four distinct binaries")
    if tuple(run["listener"] for run in report["runs"]) != ORDER:
        raise ValueError("Incorrect registration sequence")
    probes = set()
    for run in report["runs"]:
        if set(run["cases"]) != set(MATRIX):
            raise ValueError("Incomplete focus matrix")
        for case in run["cases"].values():
            probes.add((case["probe"],case["launcher"]))
            result = case["results"]
            verdict = case["summary"]
            failed = [k for k in REQUIRED if k in result and result[k] is not True]
            missing = [k for k in REQUIRED if k not in result]
            if (failed != verdict["failed"] or missing != verdict["missing"]
                    or verdict["passed"] != (not failed and not missing and not verdict["errors"])):
                raise ValueError("Inconsistent UIA verdict")
            if "managedRouting" in result:
                counts = result["managedRouting"]
                if (set(counts) != {"beforePid","otherProcess","unavailable","matchedProcess","cacheErrors"}
                        or any(type(n) is not int or n<0 for n in counts.values())
                        or sum(counts.values())!=result["managedCallbacks"]
                        or counts["matchedProcess"]!=sum(x.startswith("focusRole:") for x in case["notifications"])):
                    raise ValueError("Inconsistent managed routing counters")
            if result["keyHoldMs"] != 80:
                raise ValueError("Wrong key timing")
            for key, label in (("nativeEditorEvent","Search"),("nativeTabEvent","Row 001")):
                if result.get(key) and label not in result["nativeFocusEvents"]:
                    raise ValueError("Missing native callback")
            for key, label in (("editorFocusEvent","Search"),("focusNotification","Row 001")):
                if result.get(key) and "focus:"+label not in case["notifications"]:
                    raise ValueError("Missing managed callback")
    if len(probes)!=1:
        raise ValueError("Mixed UIA probes")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directories",type=Path,nargs=4)
    parser.add_argument("--out",type=Path,required=True)
    args = parser.parse_args()
    report = compare(args.directories)
    validate(report)
    if args.out.suffix!=".json" or args.out.exists():
        parser.error("Choose an unused JSON output")
    args.out.write_bytes((json.dumps(report,indent=2)+"\n").encode())
    failed = False
    for run in report["runs"]:
        for name,row in run["cases"].items():
            print(run["listener"],name,row["summary"]["failed"],row["summary"]["missing"])
            failed |= not row["summary"]["passed"]
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
