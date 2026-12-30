"""Check the Gallery report drawer and keyboard column resizing across themes."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile


if not __debug__:
    raise RuntimeError("Enable assertions")


def check_drawer(inspections):
    navigation, *warnings = [step["semantics"] for step in inspections]
    assert (navigation["role"], navigation["name"]) == ("Navigation", "Report navigation")
    expected = [("Check totals", True), ("Check dates", False), ("Check dates", False)]
    for field, state in zip(warnings, expected, strict=True):
        assert (field["role"], field["name"]) == ("TextInput", "Reviewer note")
        assert field["multiline"] and field["describedBy"]
        assert field["description"] == "Save or discard your changes first."
        assert field["invalid"] is False and not field["disabled"]
        assert (field["value"], field["focused"]) == state


def check_resize(inspections):
    assert len(inspections) == 23
    for step in inspections:
        header = step["semantics"]
        assert header["role"] == "ColumnHeader"
        width = step["layoutBounds"]["width"]
        assert 100 <= width <= 240
        assert header["name"] in ("Owner", f"Owner {width:g} pixels")


def check(matrix, cases):
    tests = {"report-drawer": check_drawer, "owner-resize": check_resize}
    expected = {f"{test}-{theme}-{scale}": (test, theme, scale)
                for test in tests for theme in ("light", "dark") for scale in (1, 2)}
    for job, case in zip(matrix, cases, strict=True):
        assert job["id"] == case["id"] and case["exitCode"] == 0, case["id"]
        test, theme, scale = expected.pop(case["id"])
        assert (job["theme"], job["scale"]) == (theme, scale)
        path = Path("apps/gallery") / f"{test}.json"
        assert path == Path(job["scenario"])
        actions = json.loads(path.read_bytes())
        result = case["result"]
        assert result["ok"] and result["engine"] == "native"
        assert result["behavior"] == "rust" and not result["requiresVm"]
        for step, action in zip(result["steps"], actions, strict=True):
            assert step["ok"] and step["action"] in action, (case["id"], action)
            if "inspect" in action and isinstance(action["inspect"], dict):
                assert step["semantics"]["name"] == action["inspect"]["label"]
        tests[test]([step for step in result["steps"] if step["action"] == "inspect"])
        print(case["id"], len(actions))
    assert not expected, expected


def main(cli, renderer):
    out = Path(tempfile.mkdtemp(prefix="gallery-reports-", dir="target/rust")).resolve()
    print(out, flush=True)
    matrix = Path("apps/gallery/report-matrix.json")
    proc = subprocess.run([cli, "test", "-p", "rufluent-gallery", "--engine", "native",
                           "--ruvis-path", renderer, "--matrix", matrix, "--json"], capture_output=True)
    (out / "trace.json").write_bytes(proc.stdout)
    (out / "stderr.log").write_bytes(proc.stderr)
    proc.check_returncode()
    cases = json.loads(proc.stdout)["cases"]
    check(json.loads(matrix.read_bytes()), cases)
    report = {"cli": hashlib.sha256(cli.read_bytes()).hexdigest(),
              "steps": {c["id"]: len(c["result"]["steps"]) for c in cases}}
    (out / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
