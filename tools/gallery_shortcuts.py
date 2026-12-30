"""Check placement, navigation and activation in the Gallery report shortcuts demo."""

import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile


GALLERY = Path(__file__).resolve().parents[1] / "apps" / "gallery"
# The CLI echoes operation names, but omits assertion arguments. Pin this sequence.
ACTIONS_DIGEST = "66906828b17afeb6db6c1c794dc65c39e8cbe6f6e43847531462d694c095b191"
OPEN = "Open report"
ENTRY = "Place a report shortcut"
# Zero-based step: target row, required focus, visible activity count.
# Page transitions have no specified focus destination.
VIEWS = {
    23: ("Summary", OPEN, None),
    61: ("Activity", OPEN, None),
    86: ("hidden", "Show shortcut", 2),
    117: ("Activity", OPEN, 2),
    132: ("Summary", OPEN, 3),
    143: ("away", None, None),
    150: ("Summary", None, None),
}
TOLERANCE = 1.0  # Logical-pixel edge tolerance from the Portal gate.


def require(test, message):
    if not test:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_bytes())


def history(count):
    if not count:
        return "No report opens yet."
    source = "Summary" if count in (1, 4) else "Activity"
    noun = "open" if count == 1 else "opens"
    return f"{count} {noun} in this session. Last opened from {source}."


def unique(elements, **fields):
    matches = [e for e in elements if all(e.get(k) == v for k, v in fields.items())]
    require(len(matches) == 1, f"expected one {fields}, found {len(matches)}")
    node = matches[0]
    require(node["accessibilityHidden"] is False, f"inaccessible {fields}")
    if fields.get("role") == "Button":
        require(not node["disabled"], f"disabled button {fields}")
    return node


def rect(node, field):
    box = node[field]
    require(isinstance(box, dict), f"missing {field} of {node.get('label') or node.get('elementId')}")
    x, y, width, height = [box[k] for k in ("x", "y", "width", "height")]
    require(all(math.isfinite(v) for v in (x, y, width, height)), f"nonfinite {box}")
    require(width > 0 and height > 0 and x >= 0 and y >= 0
            and x + width <= 880 and y + height <= 640, f"outside viewport {box}")
    return x, y, x + width, y + height


def geometry(nodes, slots, row, shortcut):
    for field in ("bounds", "layoutBounds"):
        rows = {k: rect(node, field) for k, node in slots.items()}
        require(rows["Summary"][3] <= rows["Activity"][1], f"overlapping rows {rows}")
        for label, box in rows.items():
            anchor = rect(unique(nodes, role="Button", label=label), field)
            require(anchor[2] <= box[0] and abs(anchor[1] + anchor[3] - box[1] - box[3]) <= 2 * TOLERANCE,
                    f"{label} anchor {anchor} does not line up with outlet {box}")
        if shortcut is None:
            continue
        x, y, right, bottom = rect(shortcut, field)
        a, b, c, d = rows[row]
        require(max(abs(x - a), abs(y - b), abs(bottom - y - 40), right - c, bottom - d) <= TOLERANCE,
                f"{field} shortcut {(x, y, right, bottom)} does not fit {row} {rows[row]}")


def check_tree(step, scale, index):
    row, expected_focus, count = VIEWS[index]
    require((step["width"], step["height"], step["scale"]) == (880, 640, scale),
            "wrong viewport or scale")
    nodes = step["elements"]
    focused = [n for n in nodes if n["focused"]]
    require(len(focused) <= 1, "more than one node has focus")
    if expected_focus:
        require(unique(nodes, role="Button", label=expected_focus)["focused"] is True,
                f"expected focus on {expected_focus}")
    if focused:
        require(not focused[0]["accessibilityHidden"] and not focused[0]["disabled"],
                "focus on an inaccessible or disabled element")
    focus = focused[0]["label"] if focused else None
    targets = {name: f"{name.lower()}-shortcuts" for name in ("Summary", "Activity")}
    if row in ("hidden", "away"):
        require(not any(n.get("label") == OPEN or n.get("text") == OPEN for n in nodes),
                "Open report still present")
    if row == "away":
        require(not any(n["elementId"] in targets.values() for n in nodes), "outlets survived exit")
        unique(nodes, role="Button", label=ENTRY)
        require(unique(nodes, role="Button", label="More actions")["expanded"] is True,
                "return did not retain expanded actions")
    else:
        slots = {name: unique(nodes, elementId=node_id) for name, node_id in targets.items()}
        shortcut = None if row == "hidden" else unique(nodes, role="Button", label=OPEN)
        geometry(nodes, slots, row, shortcut)
        placement = "The shortcut is hidden." if not shortcut else f"Open report is in {row}."
        unique(nodes, text=placement)
        if count is not None:
            unique(nodes, text=history(count))
        else:
            unique(nodes, text="Report summary")
    return f"{index}={row}/{focus or '-'}"


def check_case(case, actions, scale):
    result = case["result"]
    require(case["exitCode"] == 0 and result["ok"] is True, str(result.get("diagnostics"))[:500])
    require(result["engine"] == "native" and result["backend"] == "ruvis"
            and result["behavior"] == "rust" and result["requiresVm"] is False, "wrong host")
    require(result["entry"].replace("\\", "/").endswith("apps/gallery/src/App.rv"), "wrong entry")
    steps = result["steps"]
    require(len(steps) == len(actions), f"received {len(steps)} of {len(actions)} steps")
    observations = []
    for i, (action, step) in enumerate(zip(actions, steps, strict=True)):
        require(step["ok"] is True and step["action"] == next(iter(action)), f"step {i}: {action}")
        if step["action"] == "tree":
            try:
                observations.append(check_tree(step, scale, i))
            except (KeyError, ValueError, TypeError) as exc:
                raise ValueError(f"tree {i}: {exc}") from exc
    print(case["id"], result["execution"], len(steps), *observations)


def check(trace):
    jobs = read(GALLERY / "shortcuts-matrix.json")
    actions = read(GALLERY / "report-shortcuts.json")
    digest = hashlib.sha256(json.dumps(actions, sort_keys=True).encode()).hexdigest()
    require(digest == ACTIONS_DIGEST, "scenario changed; review tree and assertion indices")
    require([i for i, a in enumerate(actions) if "tree" in a] == list(VIEWS), "tree indices changed")
    for i, count in ((27, 0), (39, 1), (75, 2), (123, 3), (138, 4), (153, 4)):
        require(actions[i] == {"assertVisible": history(count)}, f"missing history check at {i}")
    report = read(trace)
    cases = report["cases"]
    expected = {f"shortcuts-{t}-{s}": (t, s) for t in ("light", "dark") for s in (1, 2)}
    require(len(jobs) == len(cases) == len(expected), "expected four cases")
    for job, case in zip(jobs, cases, strict=True):
        key = case["id"]
        try:
            require(key == job["id"] and key in expected, "unexpected case or order")
            require(expected.pop(key) == (job["theme"], job["scale"]), "wrong theme or scale")
            require(job["scenario"] == "apps/gallery/report-shortcuts.json", "wrong scenario")
            check_case(case, actions, job["scale"])
        except (KeyError, ValueError, TypeError) as exc:
            raise ValueError(f"{key}: {exc}") from exc
    require(report["ok"] is True, "CLI marked the matrix failed")
    print("Verified four configurations, 632 steps and 28 trees.")


def main(cli, renderer):
    out = Path(tempfile.mkdtemp(prefix="gallery-shortcuts-", dir="target/rust")).resolve()
    print(out, flush=True)
    matrix = GALLERY / "shortcuts-matrix.json"
    proc = subprocess.run([cli, "test", "-p", "rufluent-gallery", "--engine", "native",
                           "--ruvis-path", renderer, "--matrix", matrix, "--json"], capture_output=True)
    trace = out / "trace.json"
    trace.write_bytes(proc.stdout)
    (out / "stderr.log").write_bytes(proc.stderr)
    proc.check_returncode()
    check(trace)
    report = {"cli": hashlib.sha256(cli.read_bytes()).hexdigest(),
              "trace": hashlib.sha256(trace.read_bytes()).hexdigest(),
              "scenario": ACTIONS_DIGEST}
    (out / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
