"""Share a test host across scales, themes and motion settings for a single example."""
import argparse
import json
from pathlib import Path
import sys
import tempfile

from visual_matrix import VisualMatrix, digest


class MaskMatrix:
    """One CLI test matrix per entry, or all profiles of a pre-matrix capture."""

    def __init__(self, example, args, source=None):
        self.legacy = args.legacy
        self.replay = args.legacy or args.recheck
        self.source = source
        self.entry = Path(source or f"examples/{example}/src/App.rv")
        self.actions = {}
        self.cli = args.cli
        self.renderer = args.renderer
        self.root = self.replay
        if self.legacy:
            if (self.legacy / "matrix.json").exists() or (self.legacy / "capture.json").exists():
                raise ValueError("Use --recheck for a matrix capture")
            self.out = Path(tempfile.mkdtemp(dir="target/rust", prefix=example+"-legacy-")).resolve()
            print(self.out, flush=True)
            self.original = json.loads((self.legacy / "report.json").read_bytes())
            cli_hash = digest(self.cli) if self.cli.is_file() else str(self.cli)
            if len(bytes.fromhex(cli_hash)) != 32 or self.original["cli"] != cli_hash:
                raise ValueError("Wrong recorded CLI digest")
            self.report = dict(cli=cli_hash, cases={}, issues=[])
        else:
            argv = [str(self.cli), str(args.renderer), str(args.reference)]
            if args.recheck:
                argv += ["--recheck", str(args.recheck)]
            self.matrix = VisualMatrix(example, argv)
            self.root, self.out = self.matrix.root, self.matrix.out
            self.report = self.matrix.report
        self.root = self.root.resolve()

    def add(self, key, theme, scale, actions, motion=None):
        if key in self.actions:
            raise ValueError(f"Duplicate scenario {key}")
        self.actions[key] = actions
        if self.legacy:
            if self.read(key + ".json") != actions:
                raise ValueError(f"Scenario mismatch for {key}")
        else:
            self.matrix.add(key, theme, scale, actions, motion)

    def read(self, name):
        return json.loads((self.root / name).read_bytes())

    def regions(self, web, scale, record, pointer):
        if self.legacy:
            return []
        return self.matrix.regions(web, scale, record, pointer)

    def run(self):
        if self.legacy:
            results = {k: self.read(k + ".trace.json") for k in self.actions}
            expected = {Path(a["screenshot"]) for seq in self.actions.values()
                        for a in seq if "screenshot" in a}
            actual = {p for p in self.root.glob("*.png") if not p.name.endswith(".diff.png")}
            if expected != actual:
                raise ValueError("Incomplete or unexpected legacy screenshot inventory")
            files = sorted(actual | set(self.root.glob("*.json")))
            receipt = dict(recordedCli=self.report["cli"], recordedHostVerified=False,
                           hashes={p.name: digest(p) for p in files})
            (self.out / "legacy.json").write_text(json.dumps(receipt, indent=2), encoding="utf8")
        else:
            results = self.matrix.run(source=self.source)
            if len({data["executable"] for data in results.values()}) != 1:
                raise ValueError("Expected one executable for all profiles")
        for key, result in results.items():
            validate(result, self.entry, self.actions[key])
        return results

    def finish(self):
        if self.replay and not self.legacy:
            # VisualMatrix adds provenance during run. Verify it separately
            # so the comparison payload stays identical to the first score.
            if self.report.pop("rechecked") != str(self.root):
                raise ValueError("Unexpected matrix replay path")
        path = self.out / "report.json"
        if not self.legacy and self.matrix.pairs:
            self.matrix.finish()
        else:
            path.write_text(json.dumps(self.report, indent=2), encoding="utf8")
        if self.replay and self.read("report.json") != json.loads(path.read_bytes()):
            raise ValueError("Comparison differs from the archived report")
        if self.report["issues"]:
            print(self.report["issues"][:3])
        return int(bool(self.report["issues"]))


def validate_entry(data, entry):
    if not (data["ok"] and data["behavior"] == "rust" and not data["requiresVm"]
            and data["engine"] == "native" and data["backend"] == "ruvis"):
        raise ValueError(f"Unexpected runtime or failure for {entry}")
    if not Path(data["entry"]).samefile(entry):
        raise ValueError(f"Wrong entry for {entry}")


def validate(data, entry, actions):
    validate_entry(data, entry)
    for step, action in zip(data["steps"], actions, strict=True):
        if not step["ok"] or set(action) != {step["action"]}:
            raise ValueError(f"Failed or misplaced step for {entry}")


def parser(description):
    p = argparse.ArgumentParser(description=description, allow_abbrev=False)
    p.add_argument("cli", type=Path, help="CLI path, or its recorded SHA-256 with --legacy")
    p.add_argument("renderer", type=Path)
    p.add_argument("reference", type=Path)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--recheck", type=Path, help="Rescore one saved matrix without running the CLI")
    mode.add_argument("--legacy", type=Path, help="Rescore all earlier separate profile traces")
    return p


def execute(main):
    if not __debug__:
        raise RuntimeError("Enable assertions")
    try:
        return main()
    except (AssertionError, IndexError, KeyError, ValueError, RuntimeError, OSError, TypeError) as exc:
        print("Evidence check failed", repr(exc), file=sys.stderr)
        return 2
