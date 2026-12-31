"""Run or recheck the stable provider examples using one native matrix per entry."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import tempfile

from PIL import Image, ImageChops

from context_regions import add_context_box, frame_regions
from visual_matrix import VisualMatrix, digest


def edges(box):
    x, y = box["x"], box["y"]
    return x, y, x + box["width"], y + box["height"]


def scenario(actions, root, key, advance_ms):
    steps = []
    for i, action in enumerate(actions):
        if isinstance(action, list):
            steps.append({"pointerMove": action})
        elif action == "pick":
            assert i and isinstance(actions[i - 1], list)
            steps.extend({k: actions[i - 1]} for k in ("pointerDown", "pointerUp"))
        elif i:
            steps.append({"key": action})
        else:
            assert action == "start"
        steps.extend([{"advanceMs": advance_ms}, {"tree": True},
                      {"screenshot": (root / f"{key}-{i}.png").as_posix()}])
    return steps


def read_reference(reference, key, count):
    web = json.loads((reference / f"{key}.json").read_bytes())
    assert web["raster"] == "serial" and web["version"] == "9.75.0"
    assert len(web["states"]) == count
    for i, state in enumerate(web["states"]):
        assert state["hashes"] == [digest(reference / f"{key}-{i}.png")] * 5
    return web["states"]


def measure(web, native, out, scale, boxes, height=360):
    with Image.open(web) as a, Image.open(native) as b:
        assert a.size == b.size == (580 * scale, height * scale)
        r, g, b = ImageChops.difference(a.convert("RGB"), b.convert("RGB")).split()
    diff = ImageChops.lighter(ImageChops.lighter(r, g), b)
    regions = frame_regions(out, web.name, diff)
    for box in boxes:
        label = box["label"]
        add_context_box(regions, label, scale, edges(box))
        if "rule" in box:
            x, y, right, bottom = edges(box)
            line = {"top": y, "bottom": bottom - 1}[box["rule"]]
            regions[label + " rule"] = diff.crop(tuple(round(v * scale) for v in (x, line, right, line + 1)))
    return regions


def raw_names(controls, roles, ax):
    """Keep literal names alongside the existing normalized AX comparison."""
    actual = sorted((roles[n["role"]], n["label"]) for n in controls)
    expected = sorted((n["role"], n["name"]) for n in ax)
    return actual, expected


def check_form_controls(state, controls, roles, check):
    for n in controls:
        label = n["label"]
        matches = [a for a in state["ax"] if a["role"] == roles[n["role"]] and a["name"] == label]
        check(label + " AX count", len(matches), 1)
        if len(matches) != 1:
            continue
        ax, = matches
        attrs = ax["attrs"]
        check(label + " disabled", n["disabled"], attrs.get("disabled", False))
        if n["role"] == "TextInput":
            for prop in ("value", "description"):
                check(prop, n[prop], ax.get(prop))
            check("required", n["required"], attrs["required"])
            check("invalid", n["invalid"], attrs["invalid"] == "true")
        if n["role"] == "Radio":
            check(label + " checked", n["checked"], attrs["checked"] == "true")


def box_matches(box, nodes, controls, panel_text):
    label = box["label"]
    if "element_id" in box:
        return [n for n in nodes if n["elementId"] == box["element_id"]]
    if "control_name" in box:
        return [n for n in controls if n["label"] == box["control_name"]]
    if panel_text:
        return [n for n in controls if n["label"] == label] or [n for n in nodes if n["text"] == label]
    return [n for n in controls if n["label"] == label or n["elementId"] == label]


def compare(matrix, key, scale, result, states, expected_steps, roles, inspect, names, *, panel_text, height):
    assert result["behavior"] == "rust" and not result["requiresVm"]
    steps = result["steps"]
    assert len(steps) == expected_steps
    assert all(s["ok"] for s in steps)
    trees = [step["elements"] for step in steps if step["action"] == "tree"]
    metrics = matrix.report["cases"][key] = dict(steps=len(steps), maxEdge=0, boxes=0, frames=[])
    issues = matrix.report["issues"]
    ref = matrix.args.reference
    for i, (state, nodes) in enumerate(zip(states, trees, strict=True)):
        def check(name, actual, expected):
            if actual != expected:
                issues.append([key, i, name, actual, expected])

        controls = [n for n in nodes if n["role"] in roles]
        check("focus", [n["label"] for n in controls if n["focused"]],
              [n["name"] for n in state["ax"] if n["attrs"].get("focused")])
        actual, expected = raw_names(controls, roles, state["ax"])
        if actual != expected:
            names.append(dict(case=key, frame=i, actual=actual, expected=expected))
        if panel_text:
            check("AX", actual, expected)
        else:
            check("AX", sorted((r, s.strip()) for r, s in actual), sorted((r, s.strip()) for r, s in expected))
        # A structural box may share its text with a nested control. Give it
        # an independent identity without changing any reference coordinates.
        targets = inspect(i, state, nodes, controls, check) or {}
        boxes = list(state["boxes"])
        for index, target in targets.items():
            if target.keys() - {"label", "element_id", "control_name", "rule"}:
                raise ValueError("A box selector cannot override reference geometry")
            boxes[index] = dict(boxes[index], **target)
        shot = f"{key}-{i}.png"
        zones = matrix.regions(ref / shot, scale, ref / f"{key}.json", f"/states/{i}")
        zones.append(dict(name="viewport", box=[0, 0, 580, height]))
        for box in boxes:
            label = box["label"]
            zones.append(dict(name=label, box=[box[k] for k in ("x", "y", "width", "height")]))
            matches = box_matches(box, nodes, controls, panel_text)
            check(label + " count", len(matches), 1)
            if matches:
                actual = edges(matches[0]["layoutBounds"])
                error = max(abs(a - b) for a, b in zip(actual, edges(box)))
                metrics["maxEdge"] = max(metrics["maxEdge"], error)
                metrics["boxes"] += 1
                if error > 1:
                    issues.append([key, i, label, "geometry", error])
        frame = {}
        regions = measure(ref / shot, matrix.root / shot, matrix.out, scale, boxes, height)
        for name, region in regions.items():
            over = sum(region.histogram()[9:])
            frame[name] = [over, region.getextrema()[1]]
            if over > 0.01 * region.width * region.height:
                issues.append([key, i, name, "pixels", over])
        metrics["frames"].append(frame)
    print(key, len(steps), metrics["maxEdge"], len(issues), flush=True)


def with_theme(template, theme, *, root=b"<RFluentProvider>"):
    # The browser records a light document and an explicit Fluent theme.
    if template.count(root) != 1 or not root.endswith(b">") or b"theme=" in root:
        raise ValueError("Expected one unthemed root provider")
    provider = {"light": "webLight", "dark": "webDark"}[theme]
    return template.replace(root, root[:-1] + f' theme="{provider}">'.encode())


def provider_source(example, entry, theme, siblings):
    source = Path("examples") / example / "src" / f"{entry}.rv"
    if not theme:
        return source.as_posix()
    return themed_source(source, theme, siblings)


def themed_source(source, theme, siblings=(), *, root=b"<RFluentProvider>"):
    """Mount the same explicit Fluent theme as the reference in a light document."""
    data = with_theme(source.read_bytes(), theme, root=root)
    files = {source.name: data}
    key = hashlib.sha256(data)
    for name in siblings:
        body = source.with_name(name).read_bytes()
        files[name] = body
        key.update(name.encode() + b"\0" + hashlib.sha256(body).digest())
    folder = source.parents[1] / "target/contexts" / key.hexdigest()
    folder.mkdir(parents=True, exist_ok=True)
    for name, body in files.items():
        path = folder / name
        if not path.exists():
            path.write_bytes(body)
        if path.read_bytes() != body:
            raise ValueError(f"Unexpected provider fixture at {path}")
    return (folder / source.name).as_posix()


def provider_pairs(jobs, source, capture):
    """Keep the document light and set only the root Provider, as in the React fixture."""
    expected = {f"{theme}-{scale}" for theme in ("light", "dark") for scale in (1, 2)}
    if len(jobs) != len(expected) or {job["id"] for job in jobs} != expected:
        raise ValueError("Expected both themes at 1x and 2x")
    for theme in ("light", "dark"):
        pair = [dict(job, theme="light") for job in jobs if job["id"].startswith(theme + "-")]
        steps = capture(pair, theme + "-matrix", themed_source(source, theme))
        yield from zip(pair, steps, strict=True)


def run(matrix, provider, entry, count, roles, inspect, advance_ms, panel_text, siblings, height):
    cases = {}
    actions = None
    for theme in ([provider] if provider else ("light", "dark")):
        for scale in (1, 2):
            key = f"{theme}-{scale}"
            states = read_reference(matrix.args.reference, key, count)
            current = [state["action"] for state in states]
            if actions is None:
                actions = current
            assert current == actions
            steps = scenario(actions, matrix.root, key, advance_ms)
            cases[key] = (scale, states, len(steps))
            matrix.add(key, "light" if provider else theme, scale, steps, motion="reduce")
    source = provider_source(matrix.package.removeprefix("rufluent-"), entry, provider, siblings)
    matrix.files.extend(Path(source).with_name(name) for name in siblings)
    if provider:
        matrix.report["providerTheme"] = provider
    results = matrix.run(source=source)
    names = []
    for key, (scale, states, expected_steps) in cases.items():
        compare(matrix, key, scale, results[key], states, expected_steps, roles, inspect, names,
                panel_text=panel_text, height=height)
    (matrix.out / "raw-names.json").write_text(json.dumps(names, indent=2), encoding="utf-8")
    if names:
        print(f"Literal accessibility names differ in {len(names)} frames. See raw-names.json.", flush=True)
    matrix.finish()


def combine(folder, runs):
    """Expose both traces to parity_replay, keeping each capture independently replayable."""
    report = dict(cases={}, issues=[], captures={})
    for theme, root in zip(("light", "dark"), runs, strict=True):
        child = json.loads((root / "report.json").read_bytes())
        assert "rechecked" not in child and child["providerTheme"] == theme
        assert list(child["cases"]) == [f"{theme}-1", f"{theme}-2"]
        assert report.setdefault("cli", child["cli"]) == child["cli"]
        report["cases"].update(child["cases"])
        report["issues"].extend(child["issues"])
        report["captures"][theme] = str(root)
        shutil.copyfile(root / "trace.json", folder / f"{theme}.trace.json")
        shutil.copyfile(root / "ruvis-pin.json", folder / f"{theme}.trace.pin.json")
    (folder / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def verify(prefix, entry, count, roles, inspect, *, advance_ms=350, panel_text=False, siblings=(),
           height=360, preflight=None, example="providers"):
    if not __debug__:
        raise RuntimeError("Enable assertions")
    parser = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    theme = parser.add_mutually_exclusive_group()
    theme.add_argument("--provider-theme", choices=("light", "dark"))
    theme.add_argument("--system-theme", action="store_true")
    parser.add_argument("--recheck", type=Path)
    options, args = parser.parse_known_args()
    if options.recheck:
        args.extend(["--recheck", str(options.recheck)])
    if options.provider_theme or options.system_theme or options.recheck or "--help" in args or "-h" in args:
        matrix = VisualMatrix(example, argv=args, prefix=prefix)
        provider = options.provider_theme
        if matrix.args.recheck and not (provider or options.system_theme):
            provider = json.loads((matrix.root / "report.json").read_bytes()).get("providerTheme")
        if preflight and provider != "dark":
            matrix.report["preflight"] = preflight(matrix)
        run(matrix, provider, entry, count, roles, inspect, advance_ms, panel_text, siblings, height)
        report = matrix.report
    else:
        folder = Path(tempfile.mkdtemp(dir="target/rust", prefix=prefix + "-suite-")).resolve()
        print(folder, flush=True)
        runs = []
        for provider in ("light", "dark"):
            matrix = VisualMatrix(example, argv=args, prefix=prefix)
            if preflight and provider == "light":
                matrix.report["preflight"] = preflight(matrix)
            run(matrix, provider, entry, count, roles, inspect, advance_ms, panel_text, siblings, height)
            runs.append(matrix.out)
        report = combine(folder, runs)
    raise SystemExit(int(bool(report["issues"])))
