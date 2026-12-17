"""Protect verified measurements without treating partial coverage as parity."""
from evidence import sources, PAIRS
import json
from pathlib import Path
import sys


def regressions(report):
    errors = []
    for side in ("native","react"):
        if report.get("sources",{}).get(side) != sources(side):
            errors.append(f"Stale or unverified {side} evidence")
    for theme in ("light", "dark"):
        evidence = report["themes"][theme]
        if set(evidence["states"]) != set(PAIRS):
            errors.append(f"{theme} incomplete paired states")
            continue
        for tag in ("button", "input", "select"):
            if evidence["boxes"][tag]["edgeError"] > 1:
                errors.append(f"{theme} {tag} rest geometry")
        for tag in ("input","select"):
            for state in ("rest","disabled"):
                for sample in ("fill","top","bottom"):
                    reference,native = evidence["states"][state][tag][sample]
                    if reference != native:
                        errors.append(f"{theme} {state} {tag} {sample}: {reference} vs {native}")
        for state in ("rest", "button-hover", "button-press", "button-focus", "disabled"):
            button = evidence["states"][state]["button"]
            for sample in ("fill", "top", "bottom"):
                reference, native = button[sample]
                if reference != native:
                    errors.append(f"{theme} {state} {sample}: {reference} vs {native}")
        for tag in ("button", "input", "select"):
            for state in ("focus", "hover", "press"):
                if tag not in evidence["states"][f"{tag}-{state}"]:
                    errors.append(f"missing {theme} {tag}-{state}")
    return errors


if __name__ == "__main__":
    failures = []
    for scale, file in [(1,"pilot.json"),(2,"pilot-2x.json")]:
        data = json.loads((Path("catalog")/file).read_text(encoding="utf8"))
        if data["scale"] != scale:
            failures.append(f"Invalid scale in {file}")
        failures.extend(f"{scale}x {error}" for error in regressions(data))
    if failures:
        sys.exit("\n".join(failures))
    print("Verified rest geometry and established control color samples. Run audit.py --require-parity for the complete pilot matrix.")
