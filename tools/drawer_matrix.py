"""Collect drawer variants by source and score original records without launching a host."""
import argparse
import json
from pathlib import Path
import tempfile

from PIL import Image, ImageChops
from visual_matrix import digest

from ruvis_pin import check_record, renderer_path, run_matrix


def read(path):
    return json.loads(path.read_bytes())


def save(path, data):
    path.write_text(json.dumps(data, indent=2), encoding="utf8")


def edges(box):
    return box["x"], box["y"], box["x"] + box["width"], box["y"] + box["height"]


def focus_box(row, scale):
    x, y, right, bottom = edges(row)
    box = (max(0, x-4), max(0, y-4), min(1040, right+4), min(640, bottom+4))
    return tuple(round(v * scale) for v in box)


def verify_steps(data, entry, actions):
    if not (data["ok"] and data["behavior"] == "rust" and not data["requiresVm"]
            and data["engine"] == "native" and data["backend"] == "ruvis"
            and Path(data["entry"]).samefile(entry)):
        raise ValueError(f"Unexpected drawer host or entry for {entry}")
    for step, action in zip(data["steps"], actions, strict=True):
        if not step["ok"] or list(action) != [step["action"]]:
            raise ValueError(f"Unexpected step for {entry}")


class DrawerMatrix:
    def __init__(self, overlay, argv=None):
        if not __debug__:
            raise RuntimeError("Assertions required")
        parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
        parser.add_argument("cli", type=Path, help="CLI path, or archived SHA-256 for --legacy")
        parser.add_argument("renderer", type=Path)
        parser.add_argument("reference", type=Path)
        mode = parser.add_mutually_exclusive_group()
        mode.add_argument("--legacy", type=Path, help="Rescore old separate traces")
        mode.add_argument("--recheck", type=Path, help="Rescore an entire saved matrix")
        if overlay:
            parser.add_argument("--reverse", action="store_true")
        self.args = args = parser.parse_args(argv)
        self.overlay = overlay
        self.reverse = getattr(args, "reverse", False)
        self.replay = args.recheck or args.legacy
        prefix = "overlay-drawers-" if overlay else "drawers-"
        self.out = Path(tempfile.mkdtemp(dir="target/rust", prefix=prefix)).resolve()
        print(self.out, flush=True)
        self.root = self.replay.resolve() if self.replay else self.out
        if args.legacy and (self.root / "capture.json").exists():
            raise ValueError("Use --recheck for a matrix archive")
        cli = str(args.cli) if args.legacy and not args.cli.is_file() else digest(args.cli)
        if len(bytes.fromhex(cli)) != 32:
            raise ValueError("Invalid CLI digest")
        self.report = dict(cli=cli, cases={}, issues=[])
        if self.replay and read(self.root / "report.json")["cli"] != cli:
            raise ValueError("Wrong CLI")
        self.groups = {}
        self.files = set()
        self.entries = {}
        self.pending = {}
        self.extra = dict(margins={}, headings={}, issues=[])
        self.references = {}

    def fixture(self, name, text):
        folder = Path("examples/drawers/target") / self.root.name
        path = folder / (name + ".rv")
        if not self.replay and not path.exists():
            folder.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as f:
                f.write(text.encode())
        if path.read_text(encoding="utf8") != text:
            raise ValueError(f"Different generated fixture for {name}")
        return path

    def add(self, entry, key, actions, theme="light", scale=1, motion="reduce", *, scenario=None, checks=None):
        if key in self.pending:
            raise ValueError(f"Repeated case {key}")
        if scenario is None:
            scenario = self.root / (key + ".json")
            if not self.replay:
                save(scenario, actions)
            self.files.add(scenario)
        if read(scenario) != actions:
            raise ValueError(f"Scenario changed for {key}")
        self.entries[str(entry)] = digest(entry)
        self.entries[str(scenario)] = digest(scenario)
        for action in actions:
            if "screenshot" in action:
                image = Path(action["screenshot"])
                if image.parent != self.root or image in self.files:
                    raise ValueError(f"Unexpected screenshot {image}")
                self.files.add(image)
        self.groups.setdefault(entry, []).append(dict(id=key, scenario=str(scenario),
                                                      theme=theme, scale=scale, motion=motion))
        self.pending[key] = (entry, actions, checks)

    def consumer(self, entry, filename, motion, key):
        path = Path("examples/drawers") / filename
        self.add(entry, key, read(path), motion=motion, scenario=path)

    def capture(self, entry, jobs):
        matrix = self.root / (entry.stem + ".matrix.json")
        trace = self.root / (entry.stem + ".matrix.trace.json")
        if not self.replay:
            save(matrix, jobs)
            result = run_matrix(self.args.cli, self.args.renderer, "rufluent-drawers", matrix,
                                trace, entry)
            (self.out / (entry.stem + ".stderr")).write_bytes(result.stderr)
            if result.returncode:
                raise RuntimeError(f"Drawer matrix failed for {entry}. See {self.out}")
        self.files.update((matrix, trace))
        pin = trace.with_suffix(".pin.json")
        if not self.replay or pin.exists():
            check_record(pin, trace)
            self.files.add(pin)
        data = read(trace)
        if read(matrix) != jobs or not data["ok"]:
            raise ValueError(f"Matrix changed or failed for {entry}")
        hosts = set()
        for case, job in zip(data["cases"], jobs, strict=True):
            if case["id"] != job["id"] or case["exitCode"] != 0:
                raise ValueError(f"Wrong scenario order or failed case for {entry}")
            hosts.add(case["result"]["executable"])
            yield case["id"], case["result"]
        if len(hosts) != 1:
            raise ValueError(f"Expected one executable for {entry}")

    def run(self):
        results = {}
        if not self.args.legacy:
            for entry, jobs in self.groups.items():
                results.update(self.capture(entry, jobs))
        for key, (entry, actions, checks) in self.pending.items():
            trace = self.root / (key + ".trace.json")
            if not self.replay:
                save(trace, results[key])
            self.files.add(trace)
            data = read(trace)
            if not self.args.legacy and data != results[key]:
                raise ValueError(f"Trace differs from matrix for {key}")
            verify_steps(data, entry, actions)
            if checks is None:
                self.report.setdefault("nativeSteps", {})[entry.stem] = len(actions)
            else:
                self.compare(data, *checks)

    def compare(self, data, key, scale, checks, shots, states):
        metrics = self.report["cases"].setdefault(key, dict(steps=0, boxes=0, maxEdge=0, regions={}))
        metrics["steps"] += len(data["steps"])
        titles = {}
        for idx, phase, role, label, row in checks:
            step = data["steps"][idx]
            sem = step["semantics"]
            assert (sem["role"], sem["name"], sem["accessibilityHidden"]) == (role, label, False)
            if role == "Dialog":
                titles[phase] = sem["labelledBy"]
                assert sem["ariaModal"] and titles[phase]
            elif role == "Heading" and self.overlay:
                assert sem["level"] == 2 and sem["elementId"] == titles[phase]
            elif role == "Heading":
                style = step["style"]
                font = [style[k] for k in ("fontWeight", "fontSize", "lineHeight")]
                self.extra["headings"][shots[phase]] = font
                if not row["font"].startswith("600 20px / 28px ") or font != [600, 20, 28]:
                    self.extra["issues"].append([key, phase, "heading font", font, row["font"]])
            delta = max(abs(a-b) for a,b in zip(edges(row), edges(step["layoutBounds"])))
            metrics["boxes"] += 1
            metrics["maxEdge"] = max(metrics["maxEdge"], delta)
            if delta > 1:
                self.report["issues"].append([key, phase, label, "geometry", delta])
        for phase, shot in shots.items():
            web = self.args.reference / shot
            self.references[shot] = digest(web)
            assert states[phase]["frames"] == [self.references[shot]] * 5
            with Image.open(web) as a, Image.open(self.root / shot) as b:
                assert a.size == b.size == (1040*scale, 640*scale)
                r, g, b = ImageChops.difference(a.convert("RGB"), b.convert("RGB")).split()
            diff = ImageChops.lighter(ImageChops.lighter(r, g), b)
            results = metrics["regions"][phase] = {}
            for row in [None, *states[phase]["rows"]]:
                label = "viewport" if row is None else row["text"] if row["tag"] == "button" else row["part"]
                crop = diff if row is None else diff.crop(tuple(round(x*scale) for x in edges(row)))
                if row and row["tag"] == "button":
                    margin = diff.crop(focus_box(row, scale))
                    assert margin.width and margin.height
                    count = sum(margin.histogram()[9:])
                    target = results if self.overlay else self.extra["margins"].setdefault(shot, {})
                    target[label+"+4"] = [count, margin.getextrema()[1]]
                    if count > margin.width*margin.height*.01:
                        record = self.report if self.overlay else self.extra
                        record["issues"].append([key, phase, label, "focus margin", count])
                over = sum(crop.histogram()[9:])
                assert label not in results and crop.width and crop.height
                results[label] = [over, crop.getextrema()[1]]
                if over > crop.width*crop.height*.01:
                    self.report["issues"].append([key, phase, label, "pixels", over])

    def finish(self):
        self.run()
        if {p for p in self.root.glob("*.png")} != {p for p in self.files if p.suffix == ".png"}:
            raise ValueError("Unexpected image inventory")
        if any(digest(Path(p)) != h for p, h in self.entries.items()):
            raise ValueError("Changed fixture during scoring")
        receipt = dict(cli=self.report["cli"], inputs=self.entries, reference=self.references,
                       hashes={p.name: digest(p) for p in sorted(self.files)})
        if self.args.legacy:
            receipt["recordedHostVerified"] = False
            save(self.out / "legacy.json", receipt)
        else:
            receipt["renderer"] = str(renderer_path(self.args.renderer))
            if self.args.recheck and read(self.root / "capture.json") != receipt:
                raise ValueError("Capture, renderer path or reference changed")
            save(self.out / "capture.json", receipt)
        save(self.out / "report.json", self.report)
        save(self.out / "additional.json", self.extra)
        if self.replay and read(self.root / "report.json") != self.report:
            raise ValueError("Original drawer report differs")
        if self.args.recheck and read(self.root / "additional.json") != self.extra:
            raise ValueError("Additional drawer checks differ")
        errors = self.report["issues"] + self.extra["issues"]
        print(len(self.groups), "entries,", len(self.pending), "cases,", len(errors), "findings")
        return int(bool(errors))
