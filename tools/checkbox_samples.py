"""Describe exact sample discrepancies without changing the acceptance rules."""
from collections import Counter
import json
from pathlib import Path


def edges(box):
    return box["x"], box["y"], box["x"] + box["width"], box["y"] + box["height"]


def classify(report):
    counts = Counter()
    samples = {}
    for key, states in report["cases"].items():
        for name, item in states.items():
            for ref, actual, expected in zip(item["reference"]["rows"], item["comparisons"],
                                             item["semantics"], strict=True):
                label = expected["assertSemantics"]["label"]
                case = f"{key}/{name}/{label}"
                delta = max(abs(a-b) for a,b in zip(edges(ref),edges(actual["box"]),strict=True))
                if delta != actual["error"]:
                    raise ValueError("Incorrect geometry evidence " + case)
                counts["checked"] += 1
                if delta > 1:
                    counts["geometry"] += 1
                web, native = actual["colors"]
                for site, a, b in zip(("top","center"), web, native, strict=True):
                    if a == b:
                        continue
                    counts[site] += 1
                    signature = (label,site,tuple(a),tuple(b))
                    samples.setdefault(signature,[]).append(case)
    return dict(counts=counts, groups=[
        dict(label=label, site=site, web=list(a), native=list(b), cases=cases)
        for (label,site,a,b),cases in samples.items()
    ])


if __name__ == "__main__":
    results = {}
    for mode in ("binary","mixed"):
        for engine in ("quickjs","v8"):
            key = f"checkbox-{mode}-{engine}"
            result = classify(json.loads(Path(f"catalog/{key}.json").read_bytes()))
            results[key] = result
            print(key, result["counts"], len(result["groups"]), "distinct sample pairs")
    Path("catalog/checkbox-samples.json").write_bytes((json.dumps(results,indent=2)+"\n").encode())
