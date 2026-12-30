"""Sample the editable ComboBox after frame delivery and again on the next timer turn."""
import argparse
import hashlib
from collections import Counter
from pathlib import Path

from combobox_interleave import compare, line, plan, read, stable_control, summarize, write
from visual_matrix import VisualMatrix


def instrument(source):
    # Preserve the frame observer and reuse its exact option and active-item queries.
    start = source.index("        let document =", source.index("    fn observe("))
    end = source.index("    }\n    fn keyed", start)
    timer = source[start:end].replace('after_frame("observe",', 'after("settled", 1,')
    timer = timer.replace("state.current =", "state.late =").replace("state.options =", "state.rows =")
    timer = "".join(row for row in timer.splitlines(keepends=True) if "state.range =" not in row)
    result = source[:end] + timer + source[end:]
    marker = '        <span class="trace">Current {{ current }}.</span>'
    assert result.count(marker) == result.count("    current: String,") == 1
    result = result.replace("    current: String,", "    current: String,\n    late: String,\n    rows: String,")
    return result.replace(marker, marker + '\n        <span class="trace">Late {{ late }}.</span>'
                          '\n        <span class="trace">Rows {{ rows }}.</span>')


def score(raw, key, ref, report):
    compare(key, raw, ref, report)
    states = report["cases"][key]["states"]
    trees = [step["elements"] for step in raw["steps"] if step["action"] == "tree"]
    for index, (state, nodes) in enumerate(zip(states, trees, strict=True)):
        later = {"current": line(nodes, "Late") or None, "domOptions": line(nodes, "Rows")}
        state["later"] = later
        for field, value in later.items():
            early, web = state["actual"][field], state["expected"][field]
            if early == value == web:
                continue
            kind = "earlyOnly" if value == web else "lateOnly" if early == web else "both"
            report["timing"][kind].append([key, index, field, early, value, web])


def main():
    if not __debug__:
        raise RuntimeError("Assertions required")
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("cli", "renderer", "general", "composition"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--recheck", type=Path)
    parser.add_argument("--case", action="append", metavar="SUITE/NAME",
                        help="Run one named scenario in all four profiles, e.g. general/held-editor. Repeatable.")
    parser.add_argument("--rebuild-options", action="store_true",
                        help="Change options-revision on every parent history update, as in the React fixture")
    parser.add_argument("--stable-references", type=Path, nargs=2, metavar=("GENERAL", "COMPOSITION"),
                        help="Additionally score the same sealed trace against stable React children")
    args = parser.parse_args()
    argv = [str(args.cli), str(args.renderer), str(args.general)]
    if args.recheck:
        argv.extend(["--recheck", str(args.recheck)])
    matrix = VisualMatrix("comboboxes", argv, prefix="combo-timing")
    source = Path("examples/comboboxes/src/Interleave.rv")
    template = source.read_text(encoding="utf-8")
    binding = ' :options-revision="revision"'
    assert template.count(binding) == 1
    if not args.rebuild_options:
        template = template.replace(binding, "")
    expected = instrument(template).encode()
    # Rust entries must stay inside their Cargo package. Key the entry by content
    # so repeated runs can reuse the compiled host without touching src/.
    key = hashlib.sha256(expected).hexdigest()
    probe = source.parents[1] / "target" / "combo-timing" / key / "Observe.rv"
    if not args.recheck:
        probe.parent.mkdir(parents=True, exist_ok=True)
        if not probe.exists():
            with probe.open("xb") as stream:
                stream.write(expected)
    assert probe.read_bytes() == expected
    refs = {}
    stable_refs = {}
    actions = {}
    scales = {}
    plans = {}
    selected = set(args.case or ())
    if len(selected) != len(args.case or ()):
        parser.error("Duplicate --case")
    found = Counter()
    for tag, reference in (("general", args.general), ("compose", args.composition)):
        folder = matrix.out / tag
        folder.mkdir()
        manifest, groups, rows = plan(reference, folder, composition=tag == "compose")
        plans[tag] = manifest
        if args.stable_references:
            stable = args.stable_references[0 if tag == "general" else 1]
            alternate = stable_control(reference, stable, folder, manifest, groups, tag == "compose")
        # Only the regular jobs target the editable entry. Disabled uses a different template.
        for job in groups["regular"]:
            name = job["id"]
            profile = f'{job["theme"]}-{job["scale"]}-'
            assert name.startswith(profile)
            case = tag + "/" + name.removeprefix(profile)
            if selected and case not in selected:
                continue
            found[case] += 1
            key = tag + "-" + name
            if args.stable_references:
                stable_refs[key] = alternate[name]
            scales[key] = job["scale"]
            actions[key] = read(folder / (name + ".json"))
            matrix.add(key, job["theme"], job["scale"], actions[key], job["motion"])
            refs[key] = rows[name]
    if selected - found.keys():
        parser.error(f"Unknown editable scenarios: {sorted(selected - found.keys())}")
    assert found and all(count == 4 for count in found.values())
    expected_states = sum(len(rows) for rows, _, _ in refs.values())
    if not selected:
        assert (len(refs), expected_states) == (164, 1328)
    if args.recheck:
        assert read(matrix.root / "references.json") == plans
    write(matrix.out / "references.json", plans)
    report = matrix.report
    report["rebuildOptions"] = args.rebuild_options
    if selected:
        report["selection"] = sorted(selected)
    report.update(finalDom={"cases": {}}, timing={"earlyOnly": [], "lateOnly": [], "both": []})
    if stable_refs:
        assert stable_refs.keys() == refs.keys()
        control = dict(references=[str(p.resolve()) for p in args.stable_references], cases={}, issues=[],
                       finalDom={"cases": {}}, timing={"earlyOnly": [], "lateOnly": [], "both": []})
    for key, raw in matrix.run(source=probe).items():
        assert Path(raw["entry"]).resolve() == probe.resolve()
        assert raw["backend"] == "ruvis" and raw["engine"] == "native"
        for step, command in zip(raw["steps"], actions[key], strict=True):
            assert list(command) == [step["action"]]
            if step["action"] == "tree":
                assert (step["width"], step["height"], step["scale"]) == (480, 520, scales[key])
        score(raw, key, refs[key], report)
        if stable_refs:
            score(raw, key, stable_refs[key], control)
    failed = False
    for target in ([report, control] if stable_refs else [report]):
        summarize(target)
        target["measured"] = sum(len(case["states"]) for case in target["cases"].values())
        assert target["cases"].keys() == refs.keys() and target["measured"] == expected_states
        target["byField"] = dict(Counter(issue[2] for issue in target["issues"]))
        print("original" if target is report else "stable", target["byField"],
              {key: len(v) for key, v in target["timing"].items()})
        failed |= bool(target["issues"] or target["timing"]["lateOnly"] or
                       target["finalDom"]["issues"] or target["finalDom"]["unavailable"])
    if stable_refs:
        write(matrix.out / "stable.json", control)
    matrix.finish()
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
