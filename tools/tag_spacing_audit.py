"""Offline attribution of Tag spacing differences. Never replaces either strict report."""
import argparse
import json
from collections import Counter
from pathlib import Path

from PIL import Image, ImageChops

from spacing_matrix import MODES, switch_misses
from theme_regions import score
from tag_spacing import NAMES, parts
from tag_spacing_nodes import adjacent_titles
from visual_matrix import VisualMatrix, digest


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pixels(left, right):
    require(left.size == right.size, "different image dimensions")
    r, g, b = ImageChops.difference(left, right).split()
    delta = ImageChops.lighter(r, ImageChops.lighter(g, b))
    return delta.getextrema()[1], delta.point(lambda x: 255 if x > 8 else 0)


def compare(images):
    web, split_web, rust, split_rust = images
    a, b = pixels(web, rust), pixels(split_web, split_rust)
    _, reference = pixels(web, split_web)
    result = {"joined_peak": a[0], "split_peak": b[0],
              "reference": reference.histogram()[255]}
    for label, left, right in (("native", rust, split_rust), ("original", split_web, rust),
                               ("reverse", web, split_rust)):
        _, mask = pixels(left, right)
        result[label] = mask.histogram()[255]
        result[label + "_xor"] = ImageChops.difference(mask, reference).histogram()[255]
    return result


class Replay:
    """Run the existing region scorer in memory, without writing to either archive."""
    package = "tags"
    regions = VisualMatrix.regions

    def __init__(self, root):
        self.root = root
        self.pairs = []
        self.report = {"cases": {}, "issues": []}

    def evaluate(self, key, scale, reference, states, actions, trace):
        frames = [(reference / f"{key}-{mode}.png", state["rows"])
                  for mode, state in zip(MODES, states, strict=True)]
        first, last = frames[0], frames[-1]
        require(first[1] == last[1] and digest(first[0]) == digest(last[0]), f"Reference restore {key}")
        score(self, trace, key, scale, reference / (key + ".json"), actions, frames,
              size=(852, 240), find_parts=parts, probes=lambda _: [])
        issues = self.report["issues"]
        issues.extend([key, *miss] for miss in switch_misses(actions, trace["steps"]))
        if digest(self.root / first[0].name) != digest(self.root / last[0].name):
            issues.append([key, "restore"])

    def verify_original(self, original):
        for field in ("issues", "cases"):
            require(self.report[field] == original[field], f"Archived {field} changed at {self.root}")


def audit(manifest, web, split_web, rust, split_rust):
    hashes = {Path(k).resolve(): v for k, v in manifest["files"].items()}

    def checked(path):
        require(hashes.get(path.resolve()) == digest(path), f"Unverified file {path}")
        return path

    def read(path):
        return json.loads(checked(path).read_bytes())

    sources = []
    for root in (rust, split_rust):
        src = read(root / "capture.json")["source"]
        path = checked(Path(src["path"]))
        require(digest(path) == src["sha256"], f"Source drift {path}")
        sources.append(path.read_bytes())
    jsx = checked(Path("tools/reference/tag_spacing.jsx"))
    require(adjacent_titles(sources[0], jsx.read_bytes()) == sources[1], "Title boundaries changed")
    reports = [read(p / "report.json") for p in (rust, split_rust)]
    require(reports[0]["cli"] == reports[1]["cli"], "CLI mismatch")
    totals, frames = Counter(), {}
    runs = {(i, j): Replay(root) for i in range(2) for j, root in enumerate((rust, split_rust))}
    for key in ("light-1", "light-2", "dark-1", "dark-2"):
        scale = int(key[-1])
        refs = [read(p / (key + ".json")) for p in (web, split_web)]
        require(refs[0]["browser"] == refs[1]["browser"] and
                all(r["version"] == "9.75.0" for r in refs), key)
        trees, captures = [], []
        for ref, root in zip(refs, (rust, split_rust), strict=True):
            actions = read(root / (key + ".json"))
            trace = read(root / (key + ".trace.json"))
            captures.append((actions, trace))
            expected = []
            for mode, state in zip(MODES, ref["states"], strict=True):
                expected.extend(state["actions"])
                expected.extend([{"advanceMs": 600}, {"tree": True}, {"screenshot": f"{key}-{mode}.png"}])
            for action, step, want in zip(actions, trace["steps"], expected, strict=True):
                if "screenshot" in action:
                    action["screenshot"] = Path(action["screenshot"]).name
                require(action == want and step["ok"] and list(action) == [step["action"]], key)
            require(trace["behavior"] == "rust" and trace["ok"] and not trace["requiresVm"], key)
            trees.append([parts(s["elements"]) for s in trace["steps"] if s["action"] == "tree"])
            totals["steps"] += len(actions)
        for mode, a, b, u, v in zip(MODES, refs[0]["states"], refs[1]["states"], *trees, strict=True):
            name = f"{key}-{mode}.png"
            require(a["actions"] == b["actions"], name)
            for root, state, tree in ((web, a, u), (split_web, b, v)):
                require(state["mode"] == mode and state["hashes"] == [digest(root / name)] * 5, name)
                require([r["name"] for r in state["rows"]] == NAMES, name)
                for row in state["rows"]:
                    box = tree[row["name"]]["layoutBounds"]
                    require([box[k] for k in ("x", "y", "width", "height")] == row["box"], name)
                    totals["boxes"] += 1
            images = []
            for root in (web, split_web, rust, split_rust):
                with Image.open(checked(root / name)) as im:
                    require(im.size == (852 * scale, 240 * scale), name)
                    images.append(im.convert("RGB"))
            result = compare(images)
            frames[name] = result
            totals.update({k: n for k, n in result.items() if not k.endswith("_peak")})
        # Only score once the original source, actions and both image pairs have been checked.
        for (i, j), run in runs.items():
            run.evaluate(key, scale, (web, split_web)[i], refs[i]["states"], *captures[j])
    for j, report in enumerate(reports):
        runs[1, j].verify_original(report)
    scores = {}
    label = ("joined", "split")
    for (i, j), run in runs.items():
        scores[f"{label[i]}_web_{label[j]}_rust"] = {
            "issues": run.report["issues"], "regions": sum(len(p["regions"]) for p in run.pairs)}
    return {"issues": [len(r["issues"]) for r in reports], "frames": frames, "totals": totals,
            "replays": scores}


def isolated(report):
    replay = report["replays"]
    return (not replay["joined_web_joined_rust"]["issues"]
            and not replay["split_web_split_rust"]["issues"]
            and replay["joined_web_split_rust"]["issues"] == replay["split_web_joined_rust"]["issues"]
            and not report["totals"]["native_xor"] and not report["totals"]["original_xor"]
            and all(max(r["joined_peak"], r["split_peak"]) <= 8 for r in report["frames"].values()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("manifest", "joined_web", "split_web", "joined_rust", "split_rust"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError("Enable assertions")
    report = audit(json.loads(args.manifest.read_bytes()), args.joined_web, args.split_web,
                   args.joined_rust, args.split_rust)
    print(json.dumps(report, indent=2))
    if not isolated(report):
        raise SystemExit("Cannot isolate the mismatch to text boundaries")
