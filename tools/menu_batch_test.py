"""Offline menu batch regression tests. No CLI, browser or saved archive needed."""
from copy import deepcopy
from contextlib import redirect_stdout
import hashlib
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from PIL import Image
import menu_batch as batch
import ruvis_pin
from visual_matrix_test import fixture_host


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def synthetic(base, mismatch=True):
    # All panels stay closed. One focused row intentionally differs from the reference.
    folder, ref = base / "native", base / "web"
    folder.mkdir()
    (ref / "frames").mkdir(parents=True)
    binary = b"synthetic-cli"
    phases = ("rest tab open down last wrap back home escape arrow choose pointer "
              "hoverRename hoverPaste disabled disabledEnter delete again outside reverse space exit").split()
    jobs, traces, attempts = [], [], []
    report = dict(cli=digest(binary), cases={}, issues=[["light-1", "rest", "Actions", "focus", True, None]])
    if not mismatch:
        report["issues"].clear()
    pins = {}
    info = fixture_host(base)
    receipt = dict(entry=["rufluent-menus"], renderer=ruvis_pin.SOURCE, cli=digest(binary), files={})

    def write(path, data, captured=False):
        raw = data if isinstance(data, bytes) else json.dumps(data).encode()
        path.write_bytes(raw)
        pins[path.relative_to(batch.ROOT).as_posix()] = digest(raw)
        if captured:
            receipt["files"][str(path)] = digest(raw)

    for scale in (1, 2):
        stream = io.BytesIO()
        Image.new("RGB", (400 * scale, 320 * scale), "white").save(stream, format="PNG")
        png = stream.getvalue()
        frames = [digest(png)] * 5
        write(ref / "frames" / (frames[0] + ".png"), png)
        for theme in ("light", "dark"):
            key = f"{theme}-{scale}"
            states, actions, steps, regions = [], [], [], {}

            def act(action, value, **more):
                actions.append({action: value})
                steps.append(dict(ok=True, action=action, **more))

            for phase in phases:
                name = f"{key}-{phase}.png"
                attempts.append(json.dumps(dict(sample=name, scale=scale, hashes=frames)))
                write(ref / name, png)
                write(folder / name, png, True)
                if phase in {"open", "arrow", "pointer", "again", "space"}:
                    act("advanceMs", 1)
                act("assertHidden", {"label": "Actions", "role": "Menu"})
                act("assertVisible", "Events .")
                rows, regions[phase] = [], {}
                for x, label in ((10, "Actions"), (90, "After")):
                    rect = dict(x=x, y=10, width=60, height=24)
                    rows.append(dict(name=label, role="button", disabled=False, **rect))
                    sem = dict(name=label, role="Button", disabled=False, accessibilityHidden=False,
                               focused=mismatch and (key, phase, label) == ("light-1", "rest", "Actions"),
                               expanded=False, hasPopup=True)
                    act("inspect", dict(label=label, role="Button"), semantics=sem, layoutBounds=rect)
                    regions[phase][label] = [0, 0, 0, 0]
                act("screenshot", (folder / name).as_posix())
                states.append(dict(name=phase, frames=frames, action=None, hasPopup="menu", expanded="false",
                                   panel=None, rows=rows, events=[], focus=None))
            write(ref / (key + ".json"), dict(version="9.75.0", states=states))
            scenario = folder / (key + ".json")
            write(scenario, actions, True)
            jobs.append(dict(id=key, theme=theme, scale=scale, scenario=str(scenario), motion="reduce"))
            result = dict(steps=steps, behavior="rust", requiresVm=False, ok=True,
                          executable=info["executable"], cached=bool(traces))
            traces.append(dict(id=key, result=result, exitCode=0))
            write(folder / (key + ".trace.json"), result)
            report["cases"][key] = dict(regions=regions, steps=len(steps), boxes=len(phases) * 2, maxEdge=0)
    write(ref / "frames/attempts.jsonl", "\n".join(attempts).encode())
    for rows in (jobs, traces):
        rows.sort(key=lambda row: (row["id"].startswith("dark"), row["id"]))
    write(folder / "matrix.json", jobs, True)
    write(folder / "matrix.trace.json", dict(cases=traces, ok=True), True)
    trace = folder / "matrix.trace.json"
    pin = folder / "ruvis-pin.json"
    with patch.object(ruvis_pin, "check_host", return_value=info):
        ruvis_pin.record_hosts(json.loads(trace.read_bytes()), "git",
                               {"RUVUE_CACHE_DIR": str(base / "cache" / ruvis_pin.REV)}, pin, trace)
    pins[pin.relative_to(batch.ROOT).as_posix()] = digest(pin.read_bytes())
    write(folder / "capture.json", receipt)
    write(folder / "report.json", report)
    group = dict(native=folder.relative_to(batch.ROOT).as_posix(), reference=ref.relative_to(batch.ROOT).as_posix(),
                 matrices=["fixture"], boxes=len(phases) * 8, images=len(phases) * 4, issues=len(report["issues"]), maxEdge=0,
                 mainSteps=sum(case["steps"] for case in report["cases"].values()), auxiliarySteps=0)
    for tool in ("tools/menus.py", "tools/menu_matrix.py"):
        pins[tool] = digest((batch.ROOT / tool).read_bytes())
    return dict(groups=dict(app=group), sha256=pins, totals=dict(groups=1), version=1,
                recordedCliSha256=digest(binary), recordedRendererRevision=ruvis_pin.REV, methodsAtSeal=[]), binary


class MenuBatchTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        batch.OUTPUT.mkdir(parents=True, exist_ok=True)
        temp = TemporaryDirectory(dir=batch.OUTPUT)
        cls.addClassCleanup(temp.cleanup)
        cls.base = Path(temp.name).resolve()
        cls.index, cls.binary = synthetic(cls.base)

    def run_groups(self, index, names=None):
        with TemporaryDirectory(dir=self.base) as out, patch("subprocess.Popen") as launch:
            data = batch.audit(index, names, Path(out), self.base / "cli", Path("git"), self.binary)
            launch.assert_not_called()
            return data

    def test_clean_capture(self):
        with TemporaryDirectory(dir=self.base) as folder:
            index, _ = synthetic(Path(folder), mismatch=False)
            data = self.run_groups(index)
            self.assertEqual(data["exit"], 0, data)
            self.assertEqual(data["totals"]["passed"], 1)

    def test_command_keeps_git_renderer_identity(self):
        cli = self.base / "cli"
        cli.write_bytes(self.binary)
        index = self.base / "git-index.json"
        index.write_text(json.dumps(self.index))
        args = ["menu_batch.py", str(cli), "git", "--recheck", str(index)]
        with (patch("sys.argv", args), patch.object(batch, "OUTPUT", self.base),
              patch("subprocess.Popen") as launch, redirect_stdout(io.StringIO()) as log):
            self.assertEqual(batch.main(), 1)
            launch.assert_not_called()
        report = json.loads((Path(log.getvalue().splitlines()[0]) / "report.json").read_bytes())
        self.assertEqual(report["groups"]["app"]["status"], "existing-issues")

    def test_rehashed_pin_cannot_substitute_a_different_revision(self):
        path = self.base / "native/ruvis-pin.json"
        raw = path.read_bytes()
        self.addCleanup(path.write_bytes, raw)
        pin = json.loads(raw)
        pin["revision"] = "0" * 40
        path.write_bytes(json.dumps(pin).encode())
        index = deepcopy(self.index)
        index["sha256"][path.relative_to(batch.ROOT).as_posix()] = digest(path.read_bytes())
        data = self.run_groups(index)
        self.assertEqual(data["exit"], 2)
        self.assertIn("historical Ruvis capture", data["invalid"]["app"])

    def test_existing_failure_and_single_selection(self):
        index = deepcopy(self.index)
        index["groups"]["nested"] = {}
        data = self.run_groups(index, ["app"])
        self.assertEqual(data["exit"], 1)
        self.assertEqual(data["groups"]["app"]["status"], "existing-issues")
        self.assertEqual(data["totals"]["issues"], 1)
        self.assertEqual(data["invalid"], {})

    def test_invalid_group_does_not_skip_following_group(self):
        data = self.run_groups(self.index, ["missing", "app"])
        self.assertEqual(data["exit"], 2)
        self.assertEqual(set(data["invalid"]), {"missing"})
        self.assertEqual(data["totals"]["failed"], 1)

    def test_bad_pins_for_web_trace_and_report(self):
        for suffix in ("web/light-1-rest.png", "native/capture.json", "native/matrix.trace.json",
                       "web/frames/attempts.jsonl", "native/report.json"):
            with self.subTest(suffix=suffix):
                index = deepcopy(self.index)
                key = next(k for k in index["sha256"] if k.endswith(suffix))
                index["sha256"][key] = "0" * 64
                data = self.run_groups(index)
                self.assertEqual(data["exit"], 2)
                self.assertIn("SHA-256 mismatch", data["invalid"]["app"])

    def test_recheck_rejects_misreported_issues_even_when_pinned(self):
        path = self.base / "native/report.json"
        raw = path.read_bytes()
        self.addCleanup(path.write_bytes, raw)
        old = json.loads(raw)
        old["issues"] = []
        path.write_bytes(json.dumps(old).encode())
        index = deepcopy(self.index)
        index["sha256"][path.relative_to(batch.ROOT).as_posix()] = digest(path.read_bytes())
        data = self.run_groups(index)
        self.assertEqual(data["exit"], 2)
        self.assertIn("Original report mismatch: issues", data["invalid"]["app"])

    def test_index_and_cli_digest(self):
        path = self.base / "index.json"
        path.write_text(json.dumps(self.index))
        good = digest(path.read_bytes())
        self.assertEqual(batch.load_manifest(path, good, self.binary), (self.index, good))
        with self.assertRaisesRegex(ValueError, "index SHA-256"):
            batch.load_manifest(path, "0" * 64, self.binary)
        with self.assertRaisesRegex(ValueError, "CLI"):
            batch.load_manifest(path, good, b"changed")
        stale = dict(self.index, recordedRendererRevision="0" * 40)
        path.write_bytes(json.dumps(stale).encode())
        with self.assertRaisesRegex(ValueError, "Ruvis revision"):
            batch.load_manifest(path, digest(path.read_bytes()), self.binary)

    def test_duplicate_selection(self):
        with self.assertRaisesRegex(ValueError, "Repeated"):
            self.run_groups(self.index, ["app", "app"])


if __name__ == "__main__":
    unittest.main()
