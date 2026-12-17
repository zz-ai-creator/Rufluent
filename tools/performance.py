"""Validate the two Chrome traces and summarize per-action timings, separately by page."""
import json
import math
from pathlib import Path
from statistics import median


def distribution(samples, count):
    if len(samples) != count or any(not math.isfinite(x) or x < 0 for x in samples):
        raise ValueError("Incomplete or invalid timing series")
    return {"n": count, "median": round(median(samples), 3),
            "p95": round(sorted(samples)[math.ceil(count * .95) - 1], 3)}


def summarize(data, full):
    if data["version"] != "9.75.0" or len(data["runs"]) != 4:
        raise ValueError("Unexpected reference version or sample count")
    if full != data.get("full", False):
        raise ValueError("Incorrect workload")
    rows = []
    for i, run in enumerate(data["runs"]):
        if run["start"] != ("warm" if i else "first") or run["blockMs"] < 99:
            raise ValueError("Invalid lifecycle or stall")
        idle = run["idleEnd"]
        rows.append({
            "pageReadyMs": round(run["pageReadyMs"], 3),
            "idleTaskMs": round((idle["TaskDuration"] - run["idleStart"]["TaskDuration"]) * 1000, 3),
            "idleHeapMiB": round(idle["JSHeapUsedSize"] / 2**20, 3),
            "scrollMs": distribution(run["scrollMs"], 166 if full else 20),
            "editMs": distribution(run["editMs"], 100 if full else 10),
            "batchMs": distribution(run["batchMs"] if full else [run["batchMs"]], 100 if full else 1),
            "blockMs": round(run["blockMs"], 3),
        })
    return {"browser": data["browser"], "launchMs": round(data["launchMs"], 3), "pages": rows}


if __name__ == "__main__":
    for variant in ("short", "full"):
        file = "performance-full-react" if variant == "full" else "performance-react"
        result = summarize(json.loads(Path(f"catalog/{file}.json").read_text()), variant == "full")
        print(variant, result["browser"], result["launchMs"])
        for page in result["pages"]:
            print(page)
