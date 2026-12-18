"""Cross-check progress captures for both engines, including blocked references."""
import json
from pathlib import Path

from evidence import digest

root = Path("target/progress")
fields = Path("target/progress-fields")
gallery = Path("target/progress-gallery")
engines = ("quickjs", "v8")
keys = {"light-1", "light-2", "dark-1", "dark-2"}


def read(path):
    return json.loads(path.read_bytes())


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify():
    reference = read(root/"reference.json")
    reports = []
    for engine in engines:
        progress = read(root/f"progress-{engine}.json")
        field = read(fields/engine/"report.json")
        for source in (progress, field):
            require(source["engine"] == engine and set(source["cases"]) == keys, "Incomplete matrix")
            for name, expected in source["sources"].items():
                require(digest(Path(name)) == expected, f"Changed source: {name}")
        require(progress["capture"] == reference["capture"], "Changed browser capture")
        require(progress["cliSha256"] == field["cli"], "Different CLI binaries")
        reports.append((progress,field))
    for left,right in zip(*reports,strict=True):
        for name in left.keys() | right.keys():
            if name != "engine":
                require(left[name] == right[name], f"Engine disagreement: {name}")

    def compare(first,second,expected=None):
        actual = digest(first)
        require(actual == digest(second), f"Engine pixel mismatch: {first}")
        if expected is not None:
            require(actual == expected, f"Changed capture: {first}")
        return actual

    progress, field = reports[0]
    hashes = {}
    for key in sorted(keys):
        series = progress["cases"][key]
        require(len(series)==5 and all(len(frame["rows"])==6 for frame in series), key)
        require(len(progress["limits"][key])==6 and len(field["cases"][key]["rows"])==5, key)
        for step,state in enumerate(series):
            paths = [root/f"{key}-{step}-{e}.png" for e in engines]
            hashes[paths[0].name] = compare(*paths,state["native"])
        for sample in progress["motion"][key]:
            name = f"{key}-motion-{sample['time']}.png"
            hashes[name] = compare(root/engines[0]/name,root/engines[1]/name,sample["native"])
        for mode in ("no-preference","reduce"):
            phase = f"{key}-{mode}"
            frames = {frame["time"]:frame for frame in progress["pending"][phase]}
            for time in (0,750,1500,2250,3000):
                name = f"{phase}-pending-{time}.png"
                blocked = [phase,time] in reference["unstable"]
                require((time not in frames)==blocked, f"Incorrect gate: {name}")
                expected = None if blocked else frames[time]["native"]
                hashes[name] = compare(root/engines[0]/name,root/engines[1]/name,expected)
        hashes["field-"+key] = compare(fields/engines[0]/(key+".png"),
            fields/engines[1]/(key+".png"),field["cases"][key]["hash"])
        for engine in engines:
            trace = read(gallery/f"{engine}-{key}.json")
            require(trace["ok"] and trace["engine"]==engine and len(trace["steps"])==47
                    and all(step["ok"] for step in trace["steps"]), f"Incomplete Gallery: {key}")
        for suffix in ("","-pending"):
            paths = [gallery/f"{e}-{key}{suffix}.png" for e in engines]
            hashes["gallery-"+key+suffix] = compare(*paths)
    require(len(hashes)==92, "Missing screenshot pair")
    result = dict(capture=reference["capture"],pairs=hashes,blocked=reference["unstable"],
                  progressIssues=progress["issues"],fieldIssues=field["issues"])
    (root/"summary.json").write_bytes(json.dumps(result,indent=2).encode())
    print(len(hashes),"identical pairs,",len(progress["issues"]),"progress issues,",
          len(field["issues"]),"field issues per engine")
    return bool(reference["unstable"] or progress["issues"] or field["issues"])


if __name__=="__main__":
    raise SystemExit(int(verify()))
