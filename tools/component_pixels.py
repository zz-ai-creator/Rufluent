"""Recheck frozen Chrome pairs against native matrix captures, indexed by export.

The manifest is a list of {source, components, directory, pairs} entries. Each
pair retains the original React state pointer and CSS regions. Native file names
are resolved only inside the new capture directory. An example can exercise
several components, so failed regions are reported at scenario level.
"""
import argparse
import csv
import json
from pathlib import Path
import tempfile

import gallery_pixels
import ruvis_pin


def read(path):
    return json.loads(path.read_bytes())


def captures(folder):
    traces = sorted(folder.glob("*matrix.trace.json"))
    if not traces:
        traces = sorted(folder.glob("*trace.json")) or sorted(folder.glob("*.test.json"))
    if not traces:
        raise ValueError(f"No native traces in {folder}")
    images = {}
    for trace in traces:
        pin = trace.with_suffix(".pin.json")
        if trace.name == "matrix.trace.json" and not pin.exists():
            pin = folder / "ruvis-pin.json"
        ruvis_pin.check_record(pin, trace)
        result = read(trace)
        if trace.name.endswith(".test.json"):
            key = trace.name.removesuffix(".test.json")
            matrix = [dict(id=key, scale=int(key.split("-")[1]), scenario=folder / (key + ".json"))]
            result = dict(ok=result["ok"], cases=[dict(id=key, exitCode=0, result=result)])
        elif trace.name.endswith("matrix.trace.json"):
            matrix = read(trace.with_name(trace.name.replace(".trace.json", ".json")))
        else:
            matrix = read(trace.with_name(trace.name.replace("trace.json", "matrix.json")))
        if not result["ok"]:
            raise ValueError(f"Failed matrix in {trace}")
        for job, case in zip(matrix, result["cases"], strict=True):
            row = case["result"]
            if case["id"] != job["id"] or case["exitCode"] or not row["ok"]:
                raise ValueError(f"Invalid native case {case['id']}")
            actions = read(Path(job["scenario"]))
            for step, action in zip(row["steps"], actions, strict=True):
                if not step["ok"] or (step["action"] == "screenshot") != ("screenshot" in action):
                    raise ValueError(f"Invalid native action in {trace}")
                if "screenshot" in action:
                    image = Path(action["screenshot"]).resolve()
                    if image.parent != folder or image in images:
                        raise ValueError(f"Unexpected screenshot {image}")
                    images[image] = (job["id"], job["scale"], Path(row["entry"]))
    return images


def bind(group):
    folder = Path(group["directory"]).resolve()
    images = captures(folder)
    pairs = []
    for pair in group["pairs"]:
        image = folder / Path(pair["native"]).name
        key, scale, entry = images.pop(image)
        source = Path(group["source"])
        package = source.parents[1].name
        fixture = entry.as_posix()
        if fixture in group.get("fixtures", {}):
            path = Path(group["workspace"]) / entry
            if (entry.parent != source.parents[1] / "target" / folder.name
                    or gallery_pixels.sha(path) != group["fixtures"][fixture]):
                raise ValueError(f"Changed variant {path}")
        elif entry.name != source.name or f"examples/{package}/" not in fixture:
            raise ValueError(f"Unexpected entry {entry}")
        if pair["scale"] != scale:
            raise ValueError(f"Mismatched capture for {image}")
        if not key.startswith(("dark-", "light-")) or scale not in (1, 2):
            raise ValueError(f"Unexpected matrix variant {key}")
        pairs.append(dict(pair, native=str(image), variant=key))
    if images or not pairs:
        raise ValueError(f"Incomplete pair set for {folder}")
    return pairs


def inventory(exports, groups, frames):
    by_component = {name: [] for name in exports}
    for group in groups:
        rows = [frames[p["id"]] for p in group["pairs"]]
        variants = {(p["variant"].split("-")[0], p["scale"]) for p in group["pairs"] if p.get("regions")}
        if variants != {(t, s) for t in ("dark", "light") for s in (1, 2)}:
            raise ValueError(f"Missing theme or scale for {group['source']}")
        failed = [p["id"] for p, row in zip(group["pairs"], rows, strict=True)
                  if any(z["flagged"] for z in row["regions"])]
        case = dict(source=group["source"], frames=len(rows),
                    regions=sum(len(row["regions"]) for row in rows),
                    flagged=sum(z["flagged"] for row in rows for z in row["regions"]),
                    failedFrames=failed)
        for name in group["components"]:
            by_component[name].append(case)
    return by_component


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    groups = read(args.manifest)
    exports = read(Path("docs/catalog.json"))["templateReferences"]
    for group in groups:
        def linked(name):
            if group["source"] in exports[name]["examples"]:
                return True
            parent = group.get("composedBy", {}).get(name)
            return (parent in exports and group["source"] in exports[parent]["examples"]
                    and f"crates/rufluent/src/{parent}.rv" in exports[name]["composedBy"])

        if not group["components"] or not all(map(linked, group["components"])):
            raise ValueError(f"Missing catalog reference in {group['source']}")
        group["pairs"] = bind(group)
    pairs = [p for group in groups for p in group["pairs"]]
    if not pairs:
        raise ValueError("No comparisons")
    out = Path(tempfile.mkdtemp(dir="target/rust", prefix="component-pixels-")).resolve()
    print(out, flush=True)
    summary = gallery_pixels.run(pairs, out, False)
    print(summary)
    if summary["invalid"]:
        return 2
    frames = {row["id"]: row for row in read(out / "report.json")["frames"]}
    results = inventory(exports, groups, frames)
    (out / "components.json").write_text(json.dumps(results, indent=2), encoding="utf8")
    with (out / "components.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Export", "Example", "Frames", "Regions", "Flagged regions in example", "First affected frame"])
        for name, cases in results.items():
            if not cases:
                writer.writerow([name, "untested", 0, 0, "", ""])
            for case in cases:
                writer.writerow([name, case["source"], case["frames"], case["regions"],
                                 case["flagged"], next(iter(case["failedFrames"]), "")])
    with (out / "exports.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["导出", "关联场景区域结论", "场景数", "帧数", "区域数", "超差区域数", "场景入口"])
        for name, cases in sorted(results.items()):
            failures = sum(case["flagged"] for case in cases)
            status = "待测" if not cases else "有关联区域超差" if failures else "关联区域通过"
            writer.writerow([name, status, len(cases), sum(c["frames"] for c in cases),
                             sum(c["regions"] for c in cases), failures,
                             " | ".join(c["source"] for c in cases)])
    return int(bool(summary["flagged"]) or not all(results.values()))


if __name__ == "__main__":
    raise SystemExit(main())
