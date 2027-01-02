"""Pure Python fixture tests. No compiler, script or native process."""
from contextlib import chdir, redirect_stdout
import io
import json
from pathlib import Path
from subprocess import CompletedProcess
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image

import listboxes
import listbox_batch as batch
import ruvis_pin
from visual_matrix import digest


class ListboxReviewTest(unittest.TestCase):
    def setUp(self):
        root = Path("target/rust")
        root.mkdir(parents=True, exist_ok=True)
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory(dir=root))).resolve()
        self.enterContext(patch("subprocess.Popen", side_effect=AssertionError("Unexpected process")))
        self.web = self.base / "web"
        self.web.mkdir()
        self.enterContext(patch.object(listboxes, "actions", ["start"]))
        self.box = dict(x=0, y=0, width=10, height=10, cls="fui-Listbox")
        for theme in ("light", "dark"):
            for scale in (1, 2):
                key = f"{theme}-{scale}"
                png = self.web / f"{key}-0.png"
                Image.new("RGB", (480*scale, 520*scale)).save(png)
                state = dict(action="start", hashes=[digest(png)]*5, boxes=[self.box], desc=[None],
                             history="History .", ax=[dict(role="listbox", name="List", attrs={})])
                batch.save(self.web / f"{key}.json", dict(version="9.75.0", states=[state]))

    def make(self, variant="default", receipt=False, issue=False):
        folder = self.base / variant
        folder.mkdir()
        source = "examples/listboxes/src/" + ("Controlled.rv" if variant == "controlled" else "App.rv")
        profiles = list(listboxes.plan(self.web, folder))
        jobs, cases, pairs = [], [], []
        report = dict(cli="a"*64, issues=[], cases={})
        for key, theme, scale, states, commands in profiles:
            png = folder / f"{key}-0.png"
            with Image.open(self.web / png.name) as frame:
                frame.putpixel((0, 0), (0, 0, 9))
                frame.putpixel((1, 0), (9 if issue else 8, 0, 0))
                frame.save(png)
            scenario = folder / f"{key}.json"
            batch.save(scenario, commands)
            jobs.append(dict(id=key, scale=scale, theme=theme, motion="reduce", scenario=str(scenario)))
            nodes = [dict(role="ListBox", label="List", disabled=False, focused=False,
                          layoutBounds=dict(self.box, x=2 if issue else 1), activeDescendant=None),
                     dict(role="Text", label="History .")]
            steps = [dict(action=next(iter(c)), ok=True) for c in commands]
            steps[1]["elements"] = nodes
            result = dict(ok=True, steps=steps, engine="native", backend="ruvis", entry=source,
                          behavior="rust", requiresVm=False, execution="rust-view")
            cases.append(dict(id=key, exitCode=0, result=result))
            listboxes.compare(key, scale, steps, states, self.web, folder, report, pairs, variant)
        batch.save(folder / "matrix.json", jobs)
        trace = "trace.json" if receipt and variant == "controlled" else "matrix.trace.json"
        batch.save(folder / trace, dict(ok=True, cases=cases))
        if receipt:
            capture = dict(package="rufluent-listboxes", cli=report["cli"], renderer="fixture",
                           hashes={f.name: digest(f) for f in folder.iterdir()})
            if variant == "controlled":
                capture["source"] = dict(path=source, sha256="b"*64)
                (folder / "matrix.trace.json").write_bytes((folder / trace).read_bytes())
            report["reference"] = {k: digest(self.web / f"{k}.json") for k, *_ in profiles}
            batch.save(folder / "capture.json", capture)
            batch.save(folder / "pairs.json", pairs)
        batch.save(folder / "report.json", report)
        return folder

    def run_batch(self, *folders):
        cmd = [a for folder in folders for a in ("--recheck", folder.name, str(self.web), str(folder))]
        with redirect_stdout(io.StringIO()) as output:
            code = batch.main(cmd)
        path = Path(output.getvalue().splitlines()[0])
        self.assertEqual(path.parent, (Path.cwd() / "target/rust").resolve())
        result = listboxes.read(path / "report.json")
        self.assertEqual(code, result["exit"])
        return code, path, result

    def test_groups_and_thresholds(self):
        plain, controlled = self.make(), self.make("controlled", receipt=True, issue=True)
        code, path, result = self.run_batch(plain, controlled)
        self.assertEqual(code, 1)
        self.assertEqual([g["issues"] for g in result["groups"]], [0, 6])
        self.assertEqual(result["groups"][0]["evidence"], "legacy-no-capture-receipt")
        self.assertEqual(len({p["id"] for p in listboxes.read(path / "pairs.json")}), 8)
        self.assertEqual(result["totals"]["regions"], 8)

    def test_tamper_and_continue(self):
        plain, controlled = self.make(), self.make("controlled", receipt=True)
        path = plain / "dark-1.json"
        path.write_text(path.read_text().replace("32", "64"))
        code, out, result = self.run_batch(plain, controlled)
        self.assertEqual(code, 2)
        self.assertEqual([g["exit"] for g in result["groups"]], [2, 0])
        self.assertFalse((out / "pairs.json").exists())
        (controlled / "trace.json").write_bytes((controlled / "trace.json").read_bytes() + b" ")
        self.assertEqual(self.run_batch(controlled)[0], 2)

    def test_same_pixels_and_replay(self):
        plain, controlled = self.make(), self.make("controlled", receipt=True)
        with patch.object(listboxes, "score_pixels", wraps=listboxes.score_pixels) as score:
            code, path, result = self.run_batch(plain, controlled)
        self.assertEqual(code, 0)
        self.assertEqual(result["totals"]["pairs"], 8)
        self.assertEqual(score.call_count, 2)
        self.assertEqual(result["totals"]["uniquePixelComparisons"], score.call_count)
        replay = path / "replay.json"
        args = ["--replay", str(replay), digest(replay)]
        with redirect_stdout(io.StringIO()) as output:
            self.assertEqual(batch.main(args), 0)
        repeated = Path(output.getvalue().splitlines()[0])
        for name in ("replay.json", "report.json", "pairs.json"):
            self.assertEqual(digest(path / name), digest(repeated / name))
        with self.assertRaises(SystemExit), patch("sys.stderr", io.StringIO()):
            batch.main([*args[:2], "0"*64])
        # A semantic no-op edit to a legacy trace must still break a sealed replay.
        trace = plain / "matrix.trace.json"
        trace.write_bytes(trace.read_bytes() + b" ")
        with redirect_stdout(io.StringIO()):
            self.assertEqual(batch.main(args), 2)

    def test_missing_indexed_sampling_log(self):
        with self.assertRaisesRegex(ValueError, "Missing indexed sampling log"):
            batch.review("default", self.web, self.make(), {self.web / "frames/attempts.jsonl": "0"*64})

    def test_controlled_trace_alias(self):
        controlled = self.make("controlled", receipt=True)
        alias = controlled / "matrix.trace.json"
        alias.write_bytes(alias.read_bytes() + b" ")
        self.assertEqual(self.run_batch(controlled)[0], 2)
        alias.unlink()
        self.assertEqual(self.run_batch(controlled)[0], 2)

    def test_legacy_integrity(self):
        folder = self.make()
        with self.assertRaisesRegex(ValueError, "Index mismatch"):
            batch.review("default", self.web, folder, {folder / "matrix.json": "0"*64})
        with self.assertRaisesRegex(ValueError, "Wrong entry"):
            batch.review("controlled", self.web, folder, {})
        data = folder / "matrix.trace.json"
        trace = listboxes.read(data)
        trace["cases"][0]["result"]["steps"][0]["ok"] = False
        data.write_text(json.dumps(trace))
        self.assertEqual(self.run_batch(folder)[0], 2)

    def test_duplicate_or_downgraded_archive(self):
        folder = self.make(receipt=True)
        self.assertEqual(self.run_batch(folder, folder)[0], 2)
        (folder / "capture.json").rename(folder / "lost-receipt")
        self.assertEqual(self.run_batch(folder)[0], 2)

    def test_capture_command_and_receipt_without_a_process(self):
        source = self.base / "examples/listboxes/src/Controlled.rv"
        source.parent.mkdir(parents=True)
        source.write_bytes(b"fixture")
        cli = self.base / "cli"
        cli.write_bytes(b"fixture")
        cache = self.base / "cache" / ruvis_pin.REV
        exe = cache / "hosts/listbox/app.exe"
        manifest = self.base / "crates/ruvis/Cargo.toml"
        for path in (exe, exe.with_name("icudtl.dat"), exe.parent/"Cargo.toml", exe.parent/"Cargo.lock", manifest):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(path.name.encode())
        runtime = ruvis_pin.VUE / "crates/ruvue-runtime/Cargo.toml"
        metadata = dict(packages=[dict(name="ruvue-runtime", source=None, manifest_path=str(runtime)),
                                  dict(name="ruvis", source=None,
                                       manifest_path=str(manifest), version="0.0.0")])
        checkout = dict(revision=ruvis_pin.REV, ruvue=ruvis_pin.VUE_REV,
                        snapshot=ruvis_pin.SNAPSHOT, checkout=str(self.base))

        def record(cmd, **kwargs):
            root = Path(cmd[cmd.index("--matrix") + 1]).parent
            self.assertEqual(Path(cmd[4]), source.relative_to(self.base))
            self.assertNotIn("--ruvis-path", cmd)
            self.assertEqual(Path(kwargs["env"]["RUVUE_CACHE_DIR"]), cache)
            for png in self.web.glob("*.png"):
                (root / png.name).write_bytes(png.read_bytes())
            data = listboxes.read(fixture / "trace.json")
            for case in data["cases"]:
                case["result"].update(executable=str(exe), cached=False)
            return CompletedProcess(cmd, 0, json.dumps(data).encode(), b"")

        fixture = self.make("controlled", receipt=True)
        options = [str(cli), "git", str(self.web), "--controlled", "--system-theme"]
        with chdir(self.base), redirect_stdout(io.StringIO()) as out:
            Path("target/rust").mkdir(parents=True)
            with (
                patch.dict("os.environ", RUVUE_CACHE_DIR=str(cache.parent)),
                patch.object(ruvis_pin, "metadata", return_value=metadata) as graph,
                patch.object(ruvis_pin, "check_checkout", return_value=checkout),
                patch("host_links.verify_links", return_value=dict(
                    profile="dev", sha256=ruvis_pin.digest(exe),
                    links={"ruvis": {}, "ruvue-runtime": {}})),
                patch("visual_matrix.subprocess.run", side_effect=record) as run,
            ):
                self.assertEqual(listboxes.main(options), 0)
                run.assert_called_once()
                self.assertEqual([c.args[0] for c in graph.call_args_list],
                                 [ruvis_pin.ROOT/"Cargo.toml", exe.parent/"Cargo.toml"])
            saved = Path(out.getvalue().splitlines()[0])
            self.assertEqual(digest(saved / "trace.json"), digest(saved / "matrix.trace.json"))
            self.assertEqual(listboxes.main([*options, "--recheck", str(saved)]), 0)
            self.assertEqual(batch.review("controlled", self.web, saved, {})[0]["exit"], 0)
            pin = saved / "ruvis-pin.json"
            original = pin.read_bytes()
            pin.write_text(json.dumps(dict(listboxes.read(pin), revision="wrong")), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Unverified or historical"):
                listboxes.main([*options, "--recheck", str(saved)])
            pin.write_bytes(original)
            (saved / "matrix.trace.json").write_bytes(b"{}")
            with self.assertRaisesRegex(ValueError, "alternate trace"):
                listboxes.main([*options, "--recheck", str(saved)])

    def test_malformed_usage_never_captures(self):
        with self.assertRaises(SystemExit), patch("sys.stderr", io.StringIO()):
            batch.main(["--recheck", "default", str(self.web)])
        with self.assertRaises(SystemExit), patch("sys.stderr", io.StringIO()):
            batch.main(["--recheck", "default", str(self.web), str(Path.cwd())])


if __name__ == "__main__":
    unittest.main()
