"""Run native Rust example scenarios and check every standalone example window."""
import argparse
import csv
import hashlib
import json
import ruvis_pin
import math
import os
import re
from pathlib import Path
import subprocess
import sys
import tempfile
import tomllib


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, data):
    path.write_bytes(json.dumps(data, ensure_ascii=False, indent=2).encode())


def plan(catalog):
    members = tomllib.loads(Path("Cargo.toml").read_text(encoding="utf8"))["workspace"]["members"]
    for member in sorted(members):
        if not member.startswith("examples/"):
            continue
        base = Path(member)
        package = tomllib.loads((base / "Cargo.toml").read_text(encoding="utf8"))["package"]
        metadata = package["metadata"]["ruvue"]
        main = base / metadata["entry"]
        scenario = base / metadata["scenario"]
        extra = []
        for candidate in sorted((base / "src").rglob("*.rv")):
            if candidate == main:
                continue
            text = candidate.read_text(encoding="utf8")
            markup = re.split(r"<(?:script|style)\b", text, maxsplit=1)[0]
            if re.search(r"<window\b", re.sub(r"<!--.*?-->", "", markup, flags=re.S)):
                extra.append(candidate)
        for path in [main, *extra]:
            source = path.as_posix()
            names = sorted(name for name in catalog["publicEntries"]
                           if source in catalog["templateReferences"]["R" + name]["examples"])
            yield dict(package=package["name"], source=source, sha256=digest(path), components=names,
                       scenario=scenario.as_posix() if path == main else None)


def additional_scenarios(jobs):
    """Pair standalone src/Name.rv entries with their package's Name.json."""
    used = set()
    for job in jobs:
        if job["scenario"] is not None:
            continue
        source = Path(job["source"])
        if source.parent.name != "src":
            continue
        path = source.parent.parent / (source.stem + ".json")
        if not path.is_file():
            continue
        assert path.resolve() not in used, path
        used.add(path.resolve())
        yield dict(job, scenario=path.as_posix())


def verify(job, commands, result):
    assert result["ok"] and result["engine"] == "native" and result["backend"] == "ruvis"
    assert result["behavior"] == "rust" and not result["requiresVm"]
    assert Path(result["entry"]).resolve() == Path(job["source"]).resolve(), result["entry"]
    assert commands and len(result["steps"]) == len(commands)
    if job["scenario"] is None:
        assert [s["action"] for s in result["steps"]] == ["advanceMs", "tree"] * 2
    for command, step in zip(commands, result["steps"], strict=True):
        assert step["ok"] and step["action"] == next(iter(command)), command
        if step["action"] != "tree":
            continue
        assert all(math.isfinite(step[k]) and step[k] > 0 for k in ("width", "height"))
        nodes = step["elements"]
        assert len(nodes) > 1, "Empty tree"
        for key in ("id", "elementId"):
            values = [node[key] for node in nodes if node[key] is not None]
            assert len(values) == len(set(values)), f"Duplicate {key}"
        for node in nodes:
            for key in ("bounds", "layoutBounds"):
                rect = node[key]
                assert all(math.isfinite(rect[k]) for k in ("x", "y", "width", "height"))
                assert min(rect["width"], rect["height"]) >= 0, (node["id"], rect)
    if job["scenario"] and Path(job["source"]).as_posix() == "examples/providers/src/PortalNotices.rv":
        verify_portal_notices(result["steps"])


def verify_portal_notices(steps):
    """Moving a portal must not replace its logical announcement scope."""
    positions = []
    for step in steps:
        if step["action"] != "tree":
            continue
        buttons = [node for node in step["elements"] if node["role"] == "Button"]
        assert sorted(node["label"] for node in buttons) == ["Local", "Move", "Send"]
        y = {node["label"]: node["layoutBounds"]["y"] for node in buttons}
        positions.append(y["Send"] - y["Local"])
    before, moved, restored = positions
    assert before < 0 < moved and before == restored, positions

    # The source batches Export. The destination delivers Inbox immediately.
    def batch(sequence):
        return dict(sequence=sequence, text="Export. ", assertive=True)

    local = dict(sequence=2, text="Inbox", assertive=False)
    actual = [s["announcement"] for s in steps if s["action"] == "announcement"]
    assert actual == [None, batch(1), batch(1), local, local, batch(3), batch(3), batch(4)], actual


def report(out, jobs, cases, names):
    rows = []
    for name in sorted(names):
        sources = [job["source"] for job in jobs if name in job["components"]]
        passed = [s for s in sources if cases.get(s, {}).get("ok")]
        rows.append(["R" + name, " | ".join(passed), " | ".join(sources)])
    with (out / "coverage.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["Component", "Passing template references", "All template references"])
        writer.writerows(rows)
    return sum(bool(row[1]) for row in rows)


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cli", type=Path)
    parser.add_argument("renderer", type=Path)
    parser.add_argument("--additional-scenarios", action="store_true",
                        help="Run the matching Name.json for each extra src/Name.rv instead of the startup sweep")
    args = parser.parse_args()
    cli, renderer = args.cli.resolve(strict=True), args.renderer
    subprocess.run(["git", "check-ignore", "-q", "target/rust/tmp/probe"], check=True)
    subprocess.run([sys.executable, "tools/catalog.py", "--check"], check=True)
    scratch = Path("target/rust").resolve()
    scratch.mkdir(parents=True, exist_ok=True)
    out = Path(tempfile.mkdtemp(dir=scratch, prefix="example-windows-"))
    print(out, flush=True)
    env = dict(os.environ, CARGO_INCREMENTAL="0")
    for key, folder in {"TEMP": "tmp", "TMP": "tmp", "TMPDIR": "tmp", "RUVUE_CACHE_DIR": "cache",
                        "CARGO_TARGET_DIR": "out", "CARGO_BUILD_BUILD_DIR": "build", "CARGO_HOME": "cargo"}.items():
        target = Path(env.get(key) or scratch / folder).resolve()
        if not target.is_relative_to(scratch.parent):
            target = scratch / folder
        target.mkdir(parents=True, exist_ok=True)
        env[key] = str(target)
    env = ruvis_pin.environment(renderer, env)
    probe = out / "probe.json"
    write(probe, [{"advanceMs": 32}, {"tree": True}] * 2)
    catalog = read(Path("docs/catalog.json"))
    jobs = list(plan(catalog))
    assert jobs and len(jobs) == len({job["source"] for job in jobs})
    scope = catalog["publicEntries"]
    if args.additional_scenarios:
        jobs = list(additional_scenarios(jobs))
        if not jobs:
            raise SystemExit("No additional scenarios found")
        scope = {name for job in jobs for name in job["components"]}
    cli_hash = digest(cli)
    revision = ruvis_pin.check_renderer(renderer)["revision"]
    write(out / "plan.json", dict(cli=cli_hash, renderer=str(renderer), revision=revision, jobs=jobs,
                                  mode="additional-scenarios" if args.additional_scenarios else "windows"))
    cases = {}
    for index, job in enumerate(jobs, 1):
        source = job["source"]
        assert digest(cli) == cli_hash and digest(Path(source)) == job["sha256"]
        path = Path(job["scenario"]) if job["scenario"] else probe
        scenario_hash = digest(path)
        commands = read(path)
        result = subprocess.run([cli, "test", "-p", job["package"], source, "--scenario", path,
                                 "--engine", "native", *ruvis_pin.renderer_args(renderer), "--json"],
                                capture_output=True, env=env)
        stem = f"{index:04d}-{job['package']}-{Path(source).stem}"
        trace = out / (stem + ".json")
        trace.write_bytes(result.stdout)
        (out / (stem + ".log")).write_bytes(result.stderr)
        case = dict(trace=trace.name, sha256=digest(trace), exit=result.returncode,
                    scenarioHash=scenario_hash, ok=False)
        cases[source] = case
        try:
            result.check_returncode()
            assert digest(path) == scenario_hash and digest(Path(source)) == job["sha256"]
            data = read(trace)
            verify(job, commands, data)
            ruvis_pin.record_hosts(data, renderer, env, out / (stem + ".pin.json"), trace)
            case.update(ok=True, steps=len(commands))
        except (AssertionError, subprocess.CalledProcessError, KeyError, ValueError, TypeError) as exc:
            case["error"] = repr(exc)
        print(index, len(jobs), source, case["ok"], flush=True)
        write(out / "cases.json", cases)
    assert ruvis_pin.check_renderer(renderer)["revision"] == revision
    assert digest(cli) == cli_hash
    count = report(out, jobs, cases, scope)
    failed = [key for key, case in cases.items() if not case["ok"]]
    print("Failed windows", len(failed), "Passing template references", count, "of", len(scope))
    return int(bool(failed) or count != len(scope))


if __name__ == "__main__":
    sys.exit(main())
