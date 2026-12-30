"""Check that the initiating pointer owns a repeat even without mouseup."""
import argparse
import hashlib
import itertools
import json
from pathlib import Path
import subprocess
import tempfile


def mixed(point, device, terminal, *, intercept=True, move=False, finish="end"):
    def contact(identity, kind, phase, at=point):
        return {"contact": dict(id=identity, device=kind, phase=phase, point=at)}

    def history(values):
        if intercept:
            return {"assertVisible": "Steps " + "".join(f"+{v}" for v in values) + "."}
        return {"assertVisible": "Requests " + "".join(f"Upper:{v}|" for v in values) + "."}

    def captured(count):
        return [{"assertVisible": f"Pointer releases {count}."}] if intercept else []

    releases = int(terminal == "end")
    # The second contact must neither request a step nor end the mouse hold.
    return [
        {"pointerMove": point}, contact(7, "mouse", "start"), {"advanceMs": 150},
        contact(8, device, "start"),
        *([contact(8, device, "move", [6, 6])] if move else []),
        contact(8, device, terminal, [6, 6] if move else point), history([4]),
        *captured(releases),
        {"advanceMs": 450}, history([4, 5, 5]), contact(7, "mouse", finish),
        *captured(releases + int(finish == "end")),
        {"advanceMs": 800}, history([4, 5, 5]),
    ]


def plans(pass_through):
    scenarios = {}
    if pass_through:
        ends = ("end", "cancel")
        for device, other, finish, move in itertools.product(("touch", "pen"), ends, ends, (False, True)):
            name = "-".join((device, other, finish, "outside" if move else "inside"))
            scenarios[name] = mixed([292, 24], device, other, intercept=False, move=move, finish=finish)
    else:
        single = json.loads(Path("examples/spins/release.json").read_bytes())
        assert len(single) == 25
        scenarios["intercept"] = single
        for device, terminal in itertools.product(("touch", "pen"), ("end", "cancel")):
            scenarios[device + "-" + terminal] = mixed([292, 24], device, terminal)
    for theme, scale in itertools.product(("light", "dark"), (1, 2)):
        for name, steps in scenarios.items():
            key = f"{theme}-{scale}-{name}"
            yield key, theme, scale, steps


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cli", type=Path)
    parser.add_argument("renderer", type=Path)
    parser.add_argument("--release", action="store_true")
    parser.add_argument("--pass-through", action="store_true",
                        help="Use Limits.rv without intercepting the compatibility mouse events")
    args = parser.parse_args()
    out = Path(tempfile.mkdtemp(dir="target/rust", prefix="spin-release-")).resolve()
    print(out, flush=True)
    entry = "examples/spins/src/" + ("Limits.rv" if args.pass_through else "Release.rv")
    jobs = []
    counts = {}
    for key, theme, scale, steps in plans(args.pass_through):
        path = out / (key + ".json")
        path.write_text(json.dumps(steps))
        counts[key] = len(steps)
        jobs.append(dict(id=key, theme=theme, scale=scale, scenario=str(path)))
    matrix = out / "matrix.json"
    matrix.write_text(json.dumps(jobs))
    cmd = [args.cli, "test", "-p", "rufluent-spins", entry,
           "--engine", "native", "--ruvis-path", args.renderer, "--matrix", matrix, "--json"]
    if args.release:
        cmd.append("--release")
    proc = subprocess.run(cmd, capture_output=True)
    (out / "trace.json").write_bytes(proc.stdout)
    (out / "stderr.log").write_bytes(proc.stderr)
    data = json.loads(proc.stdout)
    assert proc.returncode == 0 and data["ok"], str(data.get("diagnostics"))[:500]
    mode = "static-rust" if args.release else "rust-view"
    for case, key in zip(data["cases"], counts, strict=True):
        r = case["result"]
        assert case["id"] == key and case["exitCode"] == 0 and r["ok"], key
        assert r["behavior"] == "rust" and r["execution"] == mode and not r["requiresVm"]
        assert len(r["steps"]) == counts[key] and all(step["ok"] for step in r["steps"]), key
    report = dict(cli=hashlib.sha256(args.cli.read_bytes()).hexdigest(), execution=mode, steps=counts)
    (out / "report.json").write_text(json.dumps(report, indent=2))
    print(mode, len(counts), "cases", sum(counts.values()), "steps")


if __name__ == "__main__":
    main()
