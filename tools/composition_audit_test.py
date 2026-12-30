"""Test offline composition audit and evidence validation without running a host."""
import contextlib
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import combobox_ime as ime
import composition_audit as audit
from combobox_interleave import digest, read, write

ENTRY = "examples/comboboxes/src/Composition.rv"


def events(replace, cancelable):
    rows = [["beforeinput", "insertText", "B", False, True], ["input", "insertText", "B", False, False]]
    rows = rows * 2 if replace else []
    rows.append(["compositionstart", None, "", None, True])
    for text in (["n", "ni", "x"] if replace else ["ni", "x"]):
        rows.append(["compositionupdate", None, text, None, cancelable])
        for event in ("beforeinput", "input"):
            rows.append([event, "insertCompositionText", text, True, False])
    rows.append(["compositionend", None, "x", None, False])
    return [row + ["x", 1, 1] for row in rows]


class CompositionAuditTest(unittest.TestCase):
    def setUp(self):
        root = Path("target/rust")
        root.mkdir(exist_ok=True, parents=True)
        self.temp = tempfile.TemporaryDirectory(dir=root, prefix="composition-audit-test-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.keys = self.root / "keys"
        self.replace = self.root / "replacement"
        self.host = self.root / "host"
        self.host.mkdir()
        self.args = ["--batch", self.root, self.keys, self.replace]

    def fixture(self, invalid_native=False):
        batch = dict(cli="a" * 64, renderer="ruvis", inputs={ENTRY: "b" * 64},
                     groups={}, references={}, hosts={}, incomplete={})
        matrix, trace = [], []
        for tag, ref in (("detail", self.keys), ("replaceDetail", self.replace), ("detailEdges", self.keys)):
            folder = self.root / tag
            folder.mkdir()
            replace = tag == "replaceDetail"
            options = dict(detail=True, replace=replace, edges=tag == "detailEdges")
            names = (["caretCommit", "caretCancel", "rangeCommit", "rangeCancel"] if replace
                     else ["ArrowRight", "ArrowDown", "Enter", "Escape"])
            ref.mkdir(exist_ok=True)
            web = {name: [[e] + [None] * 7 + [name] for e in ["keydown", "keyup"]]
                   + [r + [None] for r in events(replace, True)] for name in names}
            for variant in ("light-1", "light-2", "dark-1", "dark-2"):
                write(ref / f"{variant}.json", dict(version="9.75.0", cases=web))
            batch["references"][tag] = {p.name: digest(p) for p in ref.glob("*.json")}
            jobs, expected = ime.plan(ref, folder, **options)
            text = "|".join(":".join("~" if v is None else str(v).lower() if isinstance(v, bool) else str(v)
                                     for v in r) for r in events(replace, invalid_native))
            cases = []
            for job in jobs:
                key = tag + "-" + job["id"]
                scenario = self.host / (key + ".json")
                scenario.write_bytes(Path(job["scenario"]).read_bytes())
                matrix.append(dict(job, id=key, scenario=str(scenario)))
                steps = [dict(ok=True, action=next(iter(cmd)), width=480, height=520, scale=job["scale"],
                              elements=[dict(text="Trace " + text + ".")]) for cmd in read(scenario)]
                raw = dict(entry=ENTRY, ok=True, engine="native", backend="ruvis", behavior="rust",
                           requiresVm=False, steps=steps)
                trace.append(dict(id=key, exitCode=0, result=raw))
                cases.append(dict(id=job["id"], result=raw))
            report = ime.score(jobs, expected, {"cases": cases}, batch["cli"], **options)
            write(folder / "report.json", report)
            batch["groups"][tag] = dict(cases=16, steps=len(steps) * 16, issues=len(report["issues"]),
                                        fields=None, finalIssues=0, unavailable=0)
        write(self.host / "matrix.json", matrix)
        write(self.host / "trace.json", dict(ok=True, cases=trace))
        hashes = {p.name: digest(p) for p in self.host.glob("*.json")}
        write(self.host / "capture.json", dict(cli=batch["cli"], renderer="ruvis", package="rufluent-comboboxes",
              source=dict(path=ENTRY, sha256=batch["inputs"][ENTRY]), hashes=hashes))
        batch["hosts"][ENTRY] = dict(cases=48, capture=str(self.host), sha256=digest(self.host / "capture.json"))
        write(self.root / "batch.json", batch)
        return batch

    def run_audit(self, args, code):
        with (patch.object(audit, "OUTPUT", self.root), patch.object(sys, "argv", ["audit", *map(str, args)]),
              contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()),
              patch("subprocess.run") as run):
            self.assertEqual(audit.main(), code)
        run.assert_not_called()

    def test_legacy_and_batch(self):
        batch = self.fixture()
        del batch["incomplete"]
        write(self.root / "batch.json", batch)
        self.run_audit(self.args, 0)
        report = read(next(self.root.glob("composition-audit-*/report.json")))
        self.assertEqual((report["paths"], report["steps"], report["strictMismatches"]), (48, 448, 48))
        self.assertEqual(report["totals"], {"native": 0, "browser": 112})
        self.run_audit([self.keys, self.root / "detail/report.json"], 0)
        self.run_audit([self.replace, self.root / "replaceDetail/report.json", "--replace"], 0)

    def test_standard_violations_fail_even_on_strict_match(self):
        self.fixture(invalid_native=True)
        self.run_audit(self.args, 1)
        report = read(next(self.root.glob("composition-audit-*/report.json")))
        self.assertEqual(report["strictMismatches"], 0)
        self.assertEqual(report["totals"]["native"], 112)

    def test_evidence_damage(self):
        batch = self.fixture()
        for path in ("host/matrix.json", "host/trace.json", "host/detail-light-1-Enter.json",
                     "host/capture.json", "keys/light-2.json", "replacement/dark-1.json"):
            with self.subTest(path=path):
                file = self.root / path
                original = file.read_bytes()
                file.write_bytes(original + b" ")
                self.run_audit(self.args, 2)
                file.write_bytes(original)
        for change in (dict(cli="c" * 64), dict(incomplete={"host": {}}), dict(groups={})):
            write(self.root / "batch.json", dict(batch, **change))
            self.run_audit(self.args, 2)
        write(self.root / "batch.json", batch)
        file = self.root / "detailEdges/report.json"
        report = read(file)
        report["eventFieldDiffs"] = []
        write(file, report)
        self.run_audit(self.args, 2)
        self.assertFalse(list(self.root.glob("composition-audit-*")))


if __name__ == "__main__":
    unittest.main()
