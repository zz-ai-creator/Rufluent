"""Compare a Rust themes editor-content window with the archived Fluent reference."""
import argparse
import json
from pathlib import Path

from editor_content_reference import KINDS, SIZES, verify
from helper_controls import shot_trees
from theme_regions import score
from visual_matrix import VisualMatrix, digest


NAMES = {f"{size}-{kind}" for size in SIZES for kind in KINDS}


def parts(nodes):
    found = {}
    for node in nodes:
        if node["type"] == "input":
            key = node["label"] + "/input"
        elif node["role"] == "Group" and node["label"] in NAMES:
            key = node["label"]
        else:
            continue
        if key in found:
            raise ValueError(f"Repeated editor target {key}")
        found[key] = node
    expected = NAMES | {name + "/input" for name in NAMES}
    if found.keys() != expected:
        raise ValueError(f"Editor targets changed: {sorted(expected ^ found.keys())}")
    return found


def pixel_parts(rows):
    for row in rows:
        for part in ("before", "after", "dismiss"):
            item = row.get(part)
            if item is None:
                continue
            _, _, width, height = item["box"]
            if width > 0 and height > 0:
                yield dict(name=row["name"] + "/" + part, box=item["box"])
            elif (part not in ("after", "dismiss") or row["focused"] or height != 0
                  or not row["dismiss"] or row["after"]["overflow"] != "hidden"
                  or row["after"]["box"][2:] != [0, 0]):
                raise ValueError(f"Unexpected empty content: {row['name']}/{part}")


def prepare(root, output, key):
    path = root / (key + ".json")
    actions, frames = [], []
    for state in json.loads(path.read_bytes())["states"]:
        image = root / f"{key}-{state['mode']}.png"
        actions.extend(state["actions"])
        actions.extend([{"advanceMs": 600}, {"tree": True}, {"screenshot": (output / image.name).as_posix()}])
        rows = list(state["rows"])
        rows.extend(dict(name=r["name"] + "/input", box=r["input"]["box"]) for r in state["rows"])
        frames.append((image, rows))
    return path, actions, frames


def check_state(nodes, rows):
    fields = parts(nodes)
    for row in rows:
        if "input" not in row:
            continue
        target = fields[row["name"] + "/input"]
        for key in ("value", "disabled", "focused"):
            if target[key] != row[key]:
                yield [row["name"], key, target[key], row[key]]


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions")
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--source", required=True, type=Path)
    args, remaining = parser.parse_known_args()
    matrix = VisualMatrix("themes", argv=remaining, prefix="editor-content")
    reference = matrix.args.reference
    hashes = verify(reference)
    jobs = {}
    for theme in ("light", "dark"):
        for scale in (1, 2):
            key = f"{theme}-{scale}"
            jobs[key] = prepare(reference, matrix.root, key)
            matrix.add(key, theme, scale, jobs[key][1], motion="reduce")
    results = matrix.run(source=args.source.as_posix())
    if results.keys() != jobs.keys():
        raise ValueError("Incomplete editor captures")
    for key, result in results.items():
        path, actions, frames = jobs[key]
        score(matrix, result, key, int(key[-1]), path, actions, frames, size=(840, 432),
              find_parts=parts, probes=lambda _: [], pixel_parts=pixel_parts)
        trees = shot_trees(actions, result["steps"])
        for image, rows in frames:
            matrix.report["issues"].extend([image.stem, *issue] for issue in check_state(trees[image.name], rows))
        if digest(matrix.root / frames[0][0].name) != digest(matrix.root / frames[-1][0].name):
            matrix.report["issues"].append([key, "restore"])
    if hashes != verify(reference):
        raise ValueError("Reference changed during capture")
    matrix.report["reference"] = hashes
    matrix.finish()
    print("Issues", len(matrix.report["issues"]))
    return int(bool(matrix.report["issues"]))


if __name__ == "__main__":
    raise SystemExit(main())
