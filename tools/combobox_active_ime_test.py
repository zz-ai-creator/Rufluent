"""Offline tests for the dual preedit matrices. No browser, CLI or compiler."""
import argparse
import contextlib
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import combobox_active_ime as probe
import ruvis_pin
from visual_matrix_test import fixture_host


class ActiveImeTests(unittest.TestCase):
    def test_split(self):
        stable = probe.expected("stable", "ni", "Enter")
        fresh = probe.expected("fresh", "ni", "Enter")
        self.assertEqual([row["value"] for row in stable], ["", "ni", "", "你"])
        self.assertEqual([row["value"] for row in fresh], ["", "ni", "Amber", "Amber你"])
        self.assertEqual(fresh[2]["selected"], ["Amber"])
        for variant in probe.VARIANTS:
            rows = probe.expected(variant, "Bl", "ArrowDown")
            self.assertEqual(rows[2]["active"], "Coral")
            self.assertEqual([r["composing"] for r in rows], [False, True, True, False])

    def test_saved_pair(self):
        root = Path("target/rust")
        root.mkdir(exist_ok=True, parents=True)
        with tempfile.TemporaryDirectory(dir=root) as stage, contextlib.chdir(stage):
            hosts = {v: fixture_host(Path.cwd(), v) for v in probe.VARIANTS}
            self.hosts = {k: dict(ok=True, cached=False, executable=v["executable"])
                          for k, v in hosts.items()}
            probe.SOURCE.parent.mkdir(parents=True)
            probe.SOURCE.write_bytes(b"<RCombobox" + probe.BINDING + b"/>")
            args = argparse.Namespace(cli=probe.SOURCE, renderer=Path("."), recheck=None)
            with (patch.object(probe, "sources", return_value={}),
                  patch.dict("os.environ", RUVUE_CACHE_DIR=str(Path.cwd() / "cache")),
                  patch.object(ruvis_pin, "check_renderer", return_value=hosts["fresh"]),
                  patch.object(ruvis_pin, "check_host",
                               side_effect=lambda exe, *_a, **_kw: hosts[exe.parent.name]),
                  patch.object(subprocess, "run", side_effect=self.mock_host) as launch,
                  contextlib.redirect_stdout(io.StringIO())):
                self.assertEqual(probe.run(args), 1)
                self.assertEqual(launch.call_count, 2)
                launch.side_effect = AssertionError("Unexpected CLI call during replay")
                args.recheck, = Path("target/rust").glob("combo-active-ime-*")
                report = probe.read(args.recheck / "report.json")
                self.assertEqual(report["counts"]["paths"], 32)
                self.assertEqual(report["counts"]["byField"], {"composing": 4})
                self.assertEqual(probe.run(args), 1)
                folder = args.recheck / report["groups"]["stable"]["capture"]
                scenario = folder / "light-1-ni-Enter.json"
                saved = scenario.read_bytes()
                scenario.write_text("[]", encoding="utf8")
                with self.assertRaises(ValueError):
                    probe.run(args)
                scenario.write_bytes(saved)
                report["issues"] = []
                probe.write(args.recheck / "report.json", report)
                with self.assertRaises(ValueError):
                    probe.run(args)
                self.assertEqual(launch.call_count, 2)

    def mock_host(self, command, **kwargs):
        source = command[command.index("--engine")-1]
        variant = "fresh" if source == probe.SOURCE else "stable"
        cases = []
        for job in probe.read(command[command.index("--matrix")+1]):
            _, draft, key = job["id"].rsplit("-", 2)
            rows = probe.expected(variant, draft, key)
            if variant == "stable" and draft == "ni" and key == "Enter":
                rows[2]["composing"] = True
            trees = iter(rows)
            steps = []
            for cmd in probe.read(Path(job["scenario"])):
                step = dict(action=next(iter(cmd)), ok=True)
                if "tree" in cmd:
                    r = next(trees)
                    labels = [f"{s}={str(s in r['selected']).lower()}" for s in probe.OPTIONS]
                    nodes = [dict(id=1, role="EditableComboBox", label="Colors", focused=True,
                                  expanded=r["expanded"], activeDescendant=r["active"],
                                  selection=dict(display=r["value"], composing=r["composing"]))]
                    if r["expanded"]:
                        nodes.extend(dict(role="Option", label=s, elementId=s, id=i,
                                          selected=s in r["selected"]) for i,s in enumerate(probe.OPTIONS, 2))
                    nodes.extend(dict(text=s) for s in (r["history"], f"Preedit {r['start']},{r['end']}.",
                                 "Inputs "+r["inputs"]+".", "Current "+(r["active"] or "")+".",
                                 "Options "+",".join(labels)+"."))
                    step.update(width=480, height=520, scale=job["scale"], elements=nodes)
                steps.append(step)
            raw = dict(self.hosts[variant], behavior="rust", execution="rust-view", engine="native", backend="ruvis",
                       requiresVm=False, diagnostics=[], entry=str(source), hostCache={"key": variant}, steps=steps)
            cases.append(dict(id=job["id"], exitCode=0, result=raw))
        return subprocess.CompletedProcess(command, 0, json.dumps(dict(ok=True, cases=cases)).encode(), b"")


if __name__ == "__main__":
    unittest.main()
