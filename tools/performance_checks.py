"""Check portable evidence without requiring the private frame archive."""
from performance_fixtures import FILES, VARIANTS, sha

FRAMES = ("start", "edit", "batch", "scroll-544", "scroll-1088", "scroll-1632",
          "scroll-2176", "scroll-2632", "recovery", "return")


def issues(engine, report, candidate):
    sources = {p.as_posix(): sha(p.read_bytes()) for p in FILES}
    if candidate["sources"] != sources or report["inputs"]["sources"] != sources:
        yield "stale workload"
    if report["engine"] != engine or candidate["engine"] != engine:
        yield "wrong engine"
    if report["cli"] != candidate["baselineCli"]:
        yield "different reference CLI"
    if report["boxesPerRun"] != 103 or candidate["boxes"] != 103:
        yield "incomplete geometry"
    if candidate["pressed"] != [["Row 001"], ["Item 100"]]:
        yield "wrong button payloads"
    summary = report["changedPixelsByFrame"]
    if set(summary) != {"app", *VARIANTS}:
        yield "incomplete isolation matrix"
    for name, counts in summary.items():
        if len(counts) != len(FRAMES) or any(type(n) is not int or not 0 <= n <= 480000 for n in counts):
            yield "invalid pixel counts " + name
        if name in ("app", "control", "baseline") and any(counts):
            yield "control mismatch " + name
    if tuple(report["reference"]) != FRAMES or tuple(candidate["frames"]) != FRAMES:
        yield "missing or reordered frames"
        return
    for name in FRAMES:
        frame = candidate["frames"][name]
        if frame["changed"] != 0 or frame != report["reference"][name]:
            yield "candidate mismatch " + name
