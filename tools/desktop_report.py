"""Check desktop evidence completeness without assuming missing actions passed."""
import argparse
import json
from pathlib import Path
import sys

from desktop_uia import source
from evidence import digest

REQUIRED = ("windowRole","searchEdit","rowButtons","emptyValue","keyboardFocusable",
            "editFocus","nativeEditorFocus","nativeRowFocus","editorFocusEvent","nativeEditorEvent","keyboardValue","backspace","tabToFirst",
            "focusNotification","nativeTabEvent","spaceUpdatesRows","stableFocus","invokeRestoresRows",
            "editRetained","valueNotification","nameNotification")
MATRIX = tuple(e+"-"+r for e in ("quickjs","v8") for r in ("software","gles"))


def review(name, report, manifest):
    if (report.get("listener") != manifest.get("listener") or report.get("mode") != "exercise" or report.get("binary") != manifest["binaries"][name]
            or report.get("sources") != manifest["sources"] or report.get("probe") != digest(source)
            or report.get("launcher") != digest(Path("tools/desktop_uia.py"))):
        raise ValueError("Invalid provenance for " + name)
    actual = report["results"]
    failed = [key for key in REQUIRED if key in actual and actual[key] is not True]
    missing = [key for key in REQUIRED if key not in actual]
    errors = report["errors"]
    return dict(passed=not (failed or missing or errors), failed=failed, missing=missing, errors=errors,
                ime=report.get("ime","unverified"), screenReader=report.get("screenReader","unverified"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path)
    parser.add_argument("--catalog",type=Path,help="Export portable evidence including failed checks")
    parser.add_argument("--timing",nargs=4,type=Path,help="Four 0/80/80/0 ms QuickJS software trials")
    args = parser.parse_args()
    manifest = json.loads((args.directory/"manifest.json").read_bytes())
    if set(manifest["binaries"])!=set(MATRIX) or len(set(manifest["binaries"].values()))!=4:
        raise ValueError("Expected four distinct engine and renderer builds")
    summaries = {}
    evidence = dict(manifest=manifest, cases={}, keyTiming=[])
    for name in MATRIX:
        report = json.loads((args.directory/(name+".json")).read_bytes())
        summaries[name] = review(name,report,manifest)
        print(name,summaries[name])
        evidence["cases"][name] = dict(results=report["results"],notifications=report["notifications"],
                                       summary=summaries[name],probe=report["probe"],launcher=report["launcher"])
    for path,ms in zip(args.timing or [],[0,80,80,0]):
        data = json.loads(path.read_bytes())
        result = data["results"]
        if (result["keyHoldMs"]!=ms or data["mode"]!=("immediate" if ms==0 else "exercise")
                or data["binary"]!=manifest["binaries"]["quickjs-software"] or data["probe"]!=digest(source)
                or data["sources"]!=manifest["sources"] or data["launcher"]!=digest(Path("tools/desktop_uia.py"))):
            raise ValueError("Different keyboard trial conditions")
        evidence["keyTiming"].append(dict(results=result,errors=data["errors"]))
    if args.catalog:
        if args.catalog.suffix!=".json" or args.catalog.exists():
            raise ValueError("Use a new JSON file")
        args.catalog.write_bytes((json.dumps(evidence,indent=2)+"\n").encode())
    (args.directory/"summary.json").write_bytes((json.dumps(summaries,indent=2)+"\n").encode())
    return int(any(not s["passed"] for s in summaries.values()))


if __name__ == "__main__":
    sys.exit(main())
