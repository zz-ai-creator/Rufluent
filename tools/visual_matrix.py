"""Run all variants of a native example in one test host, or verify a saved run."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

import ruvis_pin


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def static_template_order(elements):
    """Recover source order from a paint trace for a static, unrolled fixture."""
    ordered = sorted(elements, key=lambda el: el["template"])
    if len({el["template"] for el in ordered}) != len(ordered):
        raise ValueError("Repeated templates require instance-aware matching")
    return ordered


def region_from_crop(name, crop, probes, *, round_at_scale=None):
    """Export a CSS crop as a component box. The pixel auditor adds the 4px focus margin."""
    left, top, right, bottom = crop
    if right - left <= 8 or bottom - top <= 8:
        raise ValueError("Expected a nonempty region inside the focus margin")
    if round_at_scale is not None:
        # Preserve the exact device pixels sampled by scorers using round instead of int.
        probes = [[round(v * round_at_scale) / round_at_scale for v in point] for point in probes]
    return dict(name=name, box=[left + 4, top + 4, right - left - 8, bottom - top - 8], probes=probes)


class VisualMatrix:
    def __init__(self, example, argv=None, *, prefix=None):
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("cli", type=Path)
        parser.add_argument("renderer", type=Path)
        parser.add_argument("reference", type=Path)
        parser.add_argument("--pixel-grid", choices=("logical", "device"),
                            help="Match page-only DPR emulation or a scaled display")
        parser.add_argument("--recheck", type=Path, help="Check existing evidence without running the CLI")
        self.args = parser.parse_args(argv)
        self.package = "rufluent-" + example
        self.out = Path(tempfile.mkdtemp(dir="target/rust", prefix=(prefix or example) + "-")).resolve()
        print(self.out, flush=True)
        self.root = self.args.recheck.resolve() if self.args.recheck else self.out
        self.report = {"cli": digest(self.args.cli), "cases": {}, "issues": []}
        self.jobs = []
        self.files = []
        self.pairs = []

    def regions(self, web, scale, record, pointer):
        """Attach CSS areas to an existing capture without taking additional screenshots."""
        items = []
        self.pairs.append(dict(id=self.package + "/" + web.name, web=str(web.resolve()),
                               native=str(self.root / web.name), scale=scale, regions=items,
                               state=str(record.resolve()) + "#" + pointer))
        return items

    def finish(self):
        shots = sorted(str(p) for p in self.files if p.suffix == ".png")
        if sorted(pair["native"] for pair in self.pairs) != shots:
            raise ValueError("Expected one region manifest entry per captured PNG")
        (self.out / "pairs.json").write_text(json.dumps(self.pairs, indent=2), encoding="utf-8")
        (self.out / "report.json").write_text(json.dumps(self.report, indent=2), encoding="utf-8")


    def add(self, key, theme, scale, actions, motion=None):
        scenario = self.root / (key + ".json")
        if self.args.recheck:
            if actions != json.loads(scenario.read_bytes()):
                raise ValueError(f"Scenario changed for {key}")
        else:
            scenario.write_text(json.dumps(actions), encoding="utf-8")
        job = dict(id=key, theme=theme, scale=scale, scenario=str(scenario))
        if self.args.pixel_grid:
            job["pixelGrid"] = self.args.pixel_grid
        if motion:
            job["motion"] = motion
        self.jobs.append(job)
        self.files.append(scenario)
        self.files.extend(Path(a["screenshot"]) for a in actions if "screenshot" in a)

    def run(self, *, source=None, release=False, dynamic_view=False):
        source_args = [] if source is None else [source]
        source_hash = None if source is None else digest(Path(source))
        matrix = self.root / "matrix.json"
        trace = self.root / ("matrix.trace.json" if source is None else "trace.json")
        receipt = self.root / "capture.json"
        pin = self.root / "ruvis-pin.json"
        if self.args.recheck:
            ruvis_pin.check_record(pin, trace)
            if self.jobs != json.loads(matrix.read_bytes()):
                raise ValueError("Variant settings changed")
            self.report["rechecked"] = str(self.root)
        else:
            matrix.write_text(json.dumps(self.jobs, indent=2), encoding="utf-8")
            env = ruvis_pin.environment(self.args.renderer)
            proc = subprocess.run([self.args.cli, "test", "-p", self.package,
                                   *source_args, "--engine", "native",
                                   *ruvis_pin.renderer_args(self.args.renderer), "--matrix", matrix, "--json",
                                   *(["--dynamic-view"] if dynamic_view else []),
                                   *(["--release"] if release else [])],
                                  capture_output=True, env=env)
            trace.write_bytes(proc.stdout)
            (self.out / "stderr.log").write_bytes(proc.stderr)
            if proc.returncode:
                raise RuntimeError(f"Native matrix failed. See {self.out}")
        evidence = dict(package=self.package, cli=self.report["cli"], renderer=ruvis_pin.renderer_id(self.args.renderer),
                        hashes={p.name: digest(p) for p in [matrix, trace, *self.files]})
        if release:
            evidence["release"] = True
        if dynamic_view:
            evidence["dynamicView"] = True
        if source is not None:
            if digest(Path(source)) != source_hash:
                raise ValueError("Example source changed during capture")
            evidence["source"] = {"path": str(source), "sha256": source_hash}
        if len(evidence["hashes"]) != 2 + len(self.files):
            raise ValueError("Each screenshot needs a unique filename")
        if self.args.recheck and evidence != json.loads(receipt.read_bytes()):
            raise ValueError("Capture or tool identity changed")
        result = json.loads(trace.read_bytes())
        cases = result["cases"]
        if not result["ok"] or [c["id"] for c in cases] != [j["id"] for j in self.jobs]:
            raise RuntimeError(f"Unexpected native matrix result in {trace}")
        for c in cases:
            if c["exitCode"] or not c["result"]["ok"]:
                raise RuntimeError(f"Failed case {c['id']} in {trace}")
            if not self.args.recheck:
                (self.out / (c["id"] + ".trace.json")).write_text(json.dumps(c["result"]), encoding="utf-8")
        if not self.args.recheck:
            ruvis_pin.record_hosts(result, self.args.renderer, env, pin, trace)
            receipt.write_text(json.dumps(evidence, indent=2), encoding="utf-8")
        return {c["id"]: c["result"] for c in cases}
