"""Check open ComboBox preedits in two native matrices, with stable and revised options."""
import argparse
from collections import Counter
import hashlib
from itertools import product
import json
from pathlib import Path
import sys
import tempfile

from combobox_batch import sources
from combobox_interleave import digest, line, read, verify_steps, write
from visual_matrix import VisualMatrix

SOURCE = Path("examples/comboboxes/src/Interleave.rv")
BINDING = b' :options-revision="revision"'
OPTIONS = ["Amber", "Blue", "Coral", "Denim"]
STAGES = ("start", "preedit", "key", "commit")
FIELDS = ("value", "active", "history", "selected", "expanded", "focused", "start", "end")
# Chrome 159.0.8154.113, React 19.3.1, Fluent UI 9.75.0, react-combobox 9.17.10.
# activeWeb/packed.json, four profiles, two drafts and two keys. Each variant
# agrees with two controls (96 browser paths). CDP preedits, not a physical IME.
REFERENCE = "a19ce764a48ea534261a09a2a49fa965bf3e17689700ababb221541ea9fa2c55"
VARIANTS = {"stable": ("stable", "noRender", "memoStable"),
            "fresh": ("reference", "freshArray", "memoFresh")}


def entries(recheck):
    template = SOURCE.read_bytes()
    if template.count(BINDING) != 1:
        raise ValueError("Expected one options-revision binding")
    stable = template.replace(BINDING, b"")
    key = hashlib.sha256(stable).hexdigest()
    path = SOURCE.parents[1] / "target" / "combo-active-ime" / key / "Stable.rv"
    if not recheck and not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as stream:
            stream.write(stable)
    if path.read_bytes() != stable:
        raise ValueError("Stable entry differs from the expected template")
    return {"stable": path, "fresh": SOURCE}


def plan():
    for theme, scale, draft, key in product(("light", "dark"), (1, 2), ("ni", "Bl"), ("Enter", "ArrowDown")):
        actions = [{"focus": "Colors"}, {"key": "ArrowDown"}, {"tree": True},
                   {"ime": {"preedit": draft}}, {"tree": True}, {"key": key}, {"tree": True},
                   {"ime": {"commit": "你"}}, {"tree": True}]
        yield f"{theme}-{scale}-{draft}-{key}", theme, scale, draft, key, actions


def expected(variant, draft, key):
    # The input and keyup isComposing flags distinguish ongoing composition
    # from the ordinary insertText after Enter. The raw field is absent on snapshots.
    composing = "insertCompositionText:true|"

    def row(value, active, log, inputs, ime=False, opened=True, selected=None):
        return dict(value=value, active=active, history=f"History {log}.", selected=selected or [],
                    expanded=opened, focused=True, start=len(value), end=len(value),
                    composing=ime, inputs=inputs)

    fallback = "Amber" if variant == "fresh" else None
    active = "Blue" if draft == "Bl" else fallback
    log = f"+({draft})"
    start = row("", "Amber", "+", "")
    pre = row(draft, active, log, composing, True)
    if key == "Enter":
        log += "-" + (f"[{active[0]}]" if active else "")
        press = row(active or "", None, log, composing, opened=False, selected=[active] if active else [])
        value = (active or "") + "你"
        end = row(value, None, log + f"({value})" + ("[]" if active else ""),
                  composing + "insertText:false|", opened=False)
    else:
        following = {None: "Amber", "Amber": "Blue", "Blue": "Coral"}
        press = row(draft, following[active], log, composing, True)
        end = row("你", fallback, log + "(你)", composing * 2)
    return [start, pre, press, end]


def state(nodes):
    editor, = [n for n in nodes if n.get("role") == "EditableComboBox" and n.get("label") == "Colors"]
    selection = editor["selection"]
    start, end = map(int, line(nodes, "Preedit").split(","))
    pairs = [item.rsplit("=", 1) for item in line(nodes, "Options").split(",")]
    assert [name for name, _ in pairs] == OPTIONS and all(v in ("true", "false") for _, v in pairs)
    rows = [n for n in nodes if n.get("role") == "Option"]
    assert not rows or [o["label"] for o in rows] == OPTIONS
    active = editor["activeDescendant"]
    if active is not None:
        active, = [o["label"] for o in rows if o["elementId"] == active]
    return dict(value=selection["display"], active=active, history="History " + line(nodes, "History") + ".",
                selected=[name for name, v in pairs if v == "true"], expanded=editor["expanded"],
                focused=editor["focused"], start=start, end=end, composing=selection["composing"],
                inputs=line(nodes, "Inputs"), domActive=line(nodes, "Current") or None,
                visibleSelected=[o["label"] for o in rows if o["selected"]] if rows else None,
                editorId=editor["id"], optionIds=[o["id"] for o in rows])


def compare(actual, wanted):
    issues = []
    for stage, got, want in zip(STAGES, actual, wanted, strict=True):
        checks = dict(want, domActive=want["active"],
                      visibleSelected=want["selected"] if want["expanded"] else None)
        for name, value in checks.items():
            if type(got[name]) is not type(value) or got[name] != value:
                issues.append([stage, name, got[name], value])
    return issues


def group(args, variant, entry, out, old):
    argv = [str(args.cli), str(args.renderer), str(SOURCE)]
    if args.recheck is not None:
        saved = old["groups"][variant]
        folder = saved["capture"]
        if Path(folder).name != folder or not folder.startswith(variant + "-"):
            raise ValueError("Invalid capture folder")
        source = args.recheck / folder
        if digest(source / "capture.json") != saved["sha256"]:
            raise ValueError("Changed capture receipt")
        argv += ["--recheck", str(source)]
    matrix = VisualMatrix("comboboxes", argv, prefix=f"{out.name}/{variant}-")
    for name, theme, scale, _, _, actions in plan():
        matrix.add(name, theme, scale, actions)
    raw = matrix.run(source=entry)
    host, = {r["hostCache"]["key"] for r in raw.values()}
    cases, issues = {}, []
    for job, (name, _, _, draft, key, _) in zip(matrix.jobs, plan(), strict=True):
        item = raw[name]
        assert item["behavior"] == "rust" and not item["requiresVm"] and not item["diagnostics"]
        assert item["execution"] == "rust-view" and all(s["ok"] for s in item["steps"])
        verify_steps(job, item, entry.as_posix(), matrix.root)
        rows = [state(s["elements"]) for s in item["steps"] if s["action"] == "tree"]
        assert len(rows) == 4 and len({s["editorId"] for s in rows}) == 1
        assert rows[0]["optionIds"] == rows[1]["optionIds"]
        wanted = expected(variant, draft, key)
        cases[name] = dict(actual=rows, expected=wanted)
        issues.extend([name, *issue] for issue in compare(rows, wanted))
    return dict(capture=matrix.root.name, sha256=digest(matrix.root / "capture.json"),
                host=host, source=entry.as_posix(), cases=cases, issues=issues,
                steps=sum(len(r["steps"]) for r in raw.values()))


def run(args):
    if not __debug__:
        raise RuntimeError("Enable assertions")
    root = Path("target/rust")
    root.mkdir(parents=True, exist_ok=True)
    out = Path(tempfile.mkdtemp(dir=root, prefix="combo-active-ime-")).resolve()
    print(out, flush=True)
    old = read(args.recheck / "report.json") if args.recheck is not None else None
    cli, renderer = args.cli.resolve(), args.renderer.resolve()
    pins = dict(cli=digest(cli), inputs=sources(renderer), reference=REFERENCE)
    if args.recheck is not None:
        if old["pins"] != pins or set(old["groups"]) != set(VARIANTS):
            raise ValueError("Changed inputs or incomplete saved run")
    groups = {k: group(args, k, entry, out, old) for k, entry in entries(args.recheck is not None).items()}
    if pins["cli"] != digest(cli) or pins["inputs"] != sources(renderer):
        raise ValueError("Inputs changed during comparison")
    issues = [[v + "-" + row[0], *row[1:]] for v, g in groups.items() for row in g["issues"]]
    counts = dict(hosts=len(groups), paths=sum(len(g["cases"]) for g in groups.values()),
                  steps=sum(g["steps"] for g in groups.values()),
                  states=sum(len(c["actual"]) for g in groups.values() for c in g["cases"].values()),
                  failedPaths=len({r[0] for r in issues}), assertions=len(issues),
                  originalFields=sum(r[2] in FIELDS for r in issues), byField=dict(Counter(r[2] for r in issues)))
    assert (counts["paths"], counts["steps"], counts["states"]) == (32, 288, 128)
    result = dict(pins=pins, groups=groups, counts=counts, issues=issues)
    if old is not None and json.dumps(old, sort_keys=True) != json.dumps(result, sort_keys=True):
        raise ValueError("Saved report disagrees with replay")
    write(out / "report.json", result)
    print(counts)
    return int(bool(issues))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cli", type=Path)
    parser.add_argument("renderer", type=Path)
    parser.add_argument("--recheck", type=Path, help="Read the original dual capture without starting a host")
    try:
        raise SystemExit(run(parser.parse_args()))
    except (AssertionError, KeyError, TypeError, ValueError, RuntimeError, OSError, IndexError) as error:
        print(f"Incomplete comparison ({type(error).__name__}) {error}", file=sys.stderr)
        raise SystemExit(2)
