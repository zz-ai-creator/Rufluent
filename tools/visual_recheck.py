"""Recheck saved VisualMatrix suites in bounded groups, without launching a renderer.

Use --manifest FILE [--sha256 HEX] for a JSON object with a nonempty "groups"
mapping. Each named group supplies suite, cli, renderer, cwd, reference, native
and the SHA-256 hashes capture, report, pairs. Resolve paths relative to FILE.
The old workspace provides passive fixtures only. Reports go under target/rust
in the caller's directory. Use renderer "git" for the locked Git source. The scorer
checks each trace against its versioned host receipt, including on offline replay.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

import ruvis_pin

PROVIDER_ENTRIES = {
    "accordion_contexts": "Sections.rv",
    "box_context": "BoxScopes.rv",
    "grid_context": "GridScopes.rv",
    "label_contexts": "Labels.rv",
}

# These comparators all have the same CLI, --recheck path and report format.
# Keep callers on the offline path even if a directory name looks like an option.
DIRECT = (
    "flow_direction", "editor_direction", "choice_direction", "tag_direction", "table_resize_direction", "card_corners",
    "rating_direction", "toaster_placement", "nav_direction", "nav_hover", "nav_category_motion", "nav_split_motion",
    "nav_drawer_direction", "choice_themes", "dropdown_narrow", "icon_targets",
    "menu_direction", "menu_popup_direction", "menu_popup_motion",
    "menu_popup_edges", "menu_child_transition", "menu_root_transition", "menu_availability",
    "way_direction", "notice_direction", "tree_direction",
    "listbox_direction", "option_themes",
    "tag_picker_details", "picker_palette",
    "tag_spacing", "tag_spacing_nodes", "picker_spacing",
    *PROVIDER_ENTRIES,
    "tooltip_arrow", "tooltip_direction", "tooltip_reflow", "tooltips",
    "edge_direction", "badge_direction", "compound_direction", "split_direction", "icon_direction",
    "accordion", "fields", "images", "links", "listboxes", "selects", "sliders", "slider_themes", "switches",
    "checkboxes", "compound", "dropdowns", "inputs",
    "editor_tabs", "picker_tabs", "select_tabs", "textarea_drag", "textarea_resize",
    "comboboxes", "combobox_multiple", "combobox_revision", "combobox_selection_changes",
    "composition_prevent", "spin_precision", "form_type", "feedback_type", "nav_type", "overlay_type",
    "card_header", "form_rows", "overlay_shadow", "tab_space", "nav_footer", "carousel_widths",
)
SUITES = {name: (name,) for name in DIRECT}
SUITES.update({
    "menu_root_corners": ("menu_root_transition", "--corners"),
    "tag_picker": ("tag_picker",),
    "listboxes_controlled": ("listboxes", "--controlled"),
    "radios": ("checkboxes", "--radio"),
    "textareas": ("inputs", "--textarea"),
    "inputs_history": ("inputs", "--history"),
    "textareas_history": ("inputs", "--textarea", "--history"),
    "dropdowns_styles": ("dropdowns", "--styles"),
    "dropdowns_controlled": ("dropdowns", "--controlled"),
    "dropdowns_selection": ("dropdowns", "--selection"),
    "button_icons": ("compound", "--icons"),
    "menu_popup_wrapped": ("menu_popup_direction", "--wrapped"),
    "menu_popup_trigger_details": ("menu_popup_direction", "--trigger-details"),
    "menu_popup_child_wrap": ("menu_popup_direction", "--child-wrap"),
    "menu_popup_child_resize": ("menu_popup_direction", "--child-resize"),
    "menu_popup_child_group": ("menu_popup_direction", "--child-group"),
    "menu_popup_child_heading": ("menu_popup_direction", "--child-heading"),
    "menu_popup_flip": ("menu_popup_motion", "--narrow"),
    "menu_popup_above": ("menu_popup_motion", "--above"),
    "menu_popup_above_resize": ("menu_popup_motion", "--above-resize"),
    "menu_indicators": ("menu_direction", "--indicators"),
    "menu_keyboard": ("menu_direction", "--keyboard"),
    "menu_pointer": ("menu_direction", "--pointer"),
    "menu_content": ("menu_direction", "--content"),
    "menu_localized": ("menu_direction", "--localized"),
    "menu_localized_focus": ("menu_direction", "--localized-focus"),
    "menu_marks": ("menu_direction", "--marks"),
    "menu_trigger_pairs": ("menu_direction", "--triggers"),
    "menu_submenu_labels": ("menu_direction", "--submenu-labels"),
    "menu_split_actions": ("menu_direction", "--split"),
    "menu_split_links": ("menu_direction", "--split-links"),
    "menu_split_captions": ("menu_direction", "--split-captions"),
    "menu_selectable": ("menu_direction", "--selectable"),
    "menu_shortcuts": ("menu_direction", "--shortcuts"),
    "menu_bidi_shortcuts": ("menu_direction", "--bidi-shortcuts"),
    "menu_subtitles": ("menu_direction", "--subtitles"),
    "menu_button_labels": ("menu_direction", "--button-labels"),
    "menu_expanded_buttons": ("menu_direction", "--expanded-buttons"),
    "menu_activation": ("menu_availability", "--activation"),
    "menu_message_actions": ("menu_direction", "--message-actions"),
    "menu_bidi": ("menu_direction", "--bidi"),
    "menu_headings": ("menu_direction", "--headings"),
    "menu_sections": ("menu_direction", "--sections"),
    "menu_wrapping": ("menu_direction", "--wrapping"),
    "menu_buttons": ("compound", "--menu"),
    "split_buttons": ("compound", "--split"),
    "split_wrapping": ("split_direction", "--wrapping"),
    "split_message_actions": ("split_direction", "--message-actions"),
    "button_wrapping": ("split_direction", "--primary"),
    "toolbar_wrapping": ("split_direction", "--toolbar"),
    "caret_inputs": ("caret_order", "inputs"),
    "caret_textareas": ("caret_order", "textareas"),
    "dropdown_narrow_logical": ("dropdown_narrow", "--pixel-grid=logical"),
    "dropdown_narrow_device": ("dropdown_narrow", "--pixel-grid=device"),
})


def unique(items):
    obj = dict(items)
    if len(obj) != len(items):
        raise ValueError("Duplicate JSON key")
    return obj


def read(path):
    return json.loads(path.read_bytes(), object_pairs_hook=unique)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


METADATA = ("capture", "report", "pairs")
TOOLS = Path(__file__).resolve().parent


def fixtures(workspace, folder, suite, capture):
    """Copy only scorer data. Never put the old checkout on sys.path or use it as process cwd."""
    package = capture["package"]
    if not re.fullmatch(r"rufluent-[a-z0-9-]+", package):
        raise ValueError("Invalid package")
    example = Path("examples") / package.removeprefix("rufluent-")
    files = set()
    if suite in {"fields", "images", "switches", "radios", "checkboxes", "selects", "inputs",
                 "textareas", "inputs_history", "textareas_history", "textarea_drag"}:
        files.add(example / "test.json")
    if suite == "selects":
        files.add(example / "popup.json")
    if suite == "accordion":
        files.update((example / "lifecycle.json", example / "src/Lifecycle.rv"))
    if suite == "tag_spacing_nodes":
        files.update((example / "src/Spacing.rv", Path("tools/reference/tag_spacing.jsx")))
    if suite in PROVIDER_ENTRIES:
        files.add(example / "src" / PROVIDER_ENTRIES[suite])
    if suite == "box_context":
        files.add(example / "src/LegacyStatus.rv")
    if suite in {"caret_inputs", "caret_textareas"}:
        files.add(example / "src/App.rv")
    if suite in {"editor_tabs", "picker_tabs", "select_tabs", "combobox_revision", "spin_precision"}:
        files.add(Path("tools/reference") / (suite + ".jsx"))
    if suite in {"composition_prevent", "combobox_selection_changes"}:
        # This scorer also verifies the generated crate and all example source hashes.
        files.update(map(Path, ("Cargo.toml", "Cargo.lock", "crates/rufluent/ruvue-generated/views.rs",
                                "examples/comboboxes/target/ruvue/dynamic.rs")))
        for base in (Path("crates/rufluent"), example):
            files.add(base / "Cargo.toml")
            files.update(f.relative_to(workspace) for f in (workspace / base / "src").rglob("*") if f.is_file())
    if "source" in capture:
        source = Path(capture["source"]["path"])
        if not source.is_relative_to(example) or ".." in source.parts or source.suffix != ".rv":
            raise ValueError("Unexpected capture source")
        files.add(source)
    hashes = {}
    for rel in sorted(files):
        path = (workspace / rel).resolve(strict=True)
        if not path.is_relative_to(workspace) or rel.suffix not in {".rv", ".json", ".jsx", ".rs", ".css", ".toml", ".lock"}:
            raise ValueError(f"Unexpected fixture: {rel}")
        target = folder / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        body = path.read_bytes()
        hashes[rel.as_posix()] = hashlib.sha256(body).hexdigest()
        with target.open("xb") as f:
            f.write(body)
    if "source" in capture and hashes[source.as_posix()] != capture["source"]["sha256"]:
        raise ValueError("Captured source changed")
    return hashes


# Isolated mode ignores PYTHONPATH, user site packages and the working directory.
# Restore only the trusted scorer directory for its sibling imports.
OFFLINE = """
import runpy, sys
def no_spawn(event, args):
    if event in {"subprocess.Popen", "os.system", "os.exec", "os.spawn", "os.posix_spawn", "os.startfile"}:
        raise RuntimeError("Offline scorer attempted to launch a program")
sys.addaudithook(no_spawn)
sys.path.insert(0, sys.argv[1])
sys.argv = sys.argv[2:]
runpy.run_path(sys.argv[0], run_name="__main__")
"""


def tag_picker_options(scenario, reference, pairs):
    """Recover App.rv --include order and directories from the original report and pairs."""
    shared = {"tags", "editing", "pointer", "caret", "press"}
    if isinstance(scenario, str) and scenario in shared | {"locked", "button"}:
        return ["--" + scenario]
    if (not isinstance(scenario, list) or len(scenario) < 2 or not all(s in shared for s in scenario)
            or len(set(scenario)) != len(scenario)):
        raise ValueError("Invalid TagPicker scenarios")
    return host_options("rufluent-tag-picker", reference, pairs, shared, scenario)


def host_options(package, reference, pairs, shared, expected=None):
    """Recover a host's scenario order from the per-image manifest."""
    roots = {}
    for pair in read(pairs):
        owner, name, shot = pair["id"].split("/")
        web = Path(pair["web"])
        if (owner != package or not web.is_absolute() or web.name != shot
                or roots.setdefault(name, web.parent) != web.parent):
            raise ValueError(f"Inconsistent {package} pairs")
    if not roots or (expected is not None and list(roots) != expected):
        raise ValueError(f"Invalid {package} scenario order")
    first = next(iter(roots))
    if roots[first] != reference or not (
        roots.keys() <= shared or (package == "rufluent-comboboxes" and list(roots) == ["freeform"])
    ):
        raise ValueError(f"Unexpected {package} scenarios or first reference")
    options = [] if first == "default" else ["--" + first]
    for name, root in list(roots.items())[1:]:
        options.extend(["--include", name, root])
    return options


def check(job, cli, renderer, folder, plan=None):
    name, reference, native = job
    row = dict(suite=name, reference=str(reference), native=str(native), logs=str(folder), exit=2)
    try:
        folder.mkdir()
        archive = {k: digest(native / f"{k}.json") for k in METADATA}
        previous = read(native / "report.json")
        if not isinstance(previous, dict) or previous.get("cli") != digest(cli) or "rechecked" in previous:
            raise ValueError("Expected the original report for this CLI")
        module, *variant = SUITES[name]
        script = TOOLS / (module + ".py")
        prefix = [sys.executable, "-B"]
        run_dir = None
        destination = Path("target/rust").resolve()
        if plan is not None:
            workspace, pins = plan
            if archive != pins:
                raise ValueError("Archive does not match the manifest")
            capture = read(native / "capture.json")
            if capture["cli"] != previous["cli"] or capture["renderer"] != ruvis_pin.renderer_id(renderer):
                raise ValueError("Capture identity differs")
            if script.resolve(strict=True) != script:
                raise ValueError("Unexpected scorer location")
            row.update(cli=str(cli), cliSha256=previous["cli"], renderer=str(renderer), cwd=str(workspace),
                       scorer=digest(script), fixtures=fixtures(workspace, folder, name, capture))
            run_dir = folder
            destination = folder / "target/rust"
            destination.mkdir(parents=True)
            prefix += ["-I", "-X", "utf8", "-c", OFFLINE, TOOLS]
        if name == "tag_picker":
            variant = tag_picker_options(previous["scenario"], reference, native / "pairs.json")
        elif name in PROVIDER_ENTRIES and "providerTheme" in previous:
            if previous["providerTheme"] not in ("light", "dark"):
                raise ValueError("Invalid provider theme")
            variant = ["--provider-theme", previous["providerTheme"]]
        elif name == "comboboxes":
            variant = host_options("rufluent-comboboxes", reference, native / "pairs.json", {"default", "editing"})
        command = [*prefix, script, *variant, cli, renderer, reference, "--recheck", native]
        # Each scorer gets a fresh interpreter. Some suites parse arguments at import.
        env = dict(os.environ, PYTHONIOENCODING="utf8")
        env.pop("PYTHONPATH", None)
        proc = subprocess.run(command, cwd=run_dir, env=env, capture_output=True)
        (folder / "stdout.log").write_bytes(proc.stdout)
        (folder / "stderr.log").write_bytes(proc.stderr)
        lines = proc.stdout.decode("utf-8", errors="replace").splitlines()
        if not lines or proc.returncode not in (0, 1):
            error = proc.stderr.decode("utf-8", errors="replace").strip().splitlines()
            raise ValueError(error[-1] if error else "Scorer failed. Check stderr.log")
        output = Path(lines[0]).resolve()
        if not output.is_relative_to(destination) or output == native:
            raise ValueError("Unexpected report directory")
        if plan is not None and (output.parent != destination or any(
                (output / file).resolve().parent != output for file in ("report.json", "pairs.json"))):
            raise ValueError("Scorer output escaped its group")
        row["output"] = str(output)
        if not (output / "report.json").is_file():
            error = proc.stderr.decode("utf-8", errors="replace").strip().splitlines()
            raise ValueError(error[-1] if error else "Missing report")
        current = read(output / "report.json")
        if current != dict(previous, rechecked=str(native)):
            raise ValueError("The rescored report differs from the original")
        pairs = read(output / "pairs.json")
        if pairs != read(native / "pairs.json"):
            raise ValueError("Image pairs or regions changed")
        if any(digest(native / f"{k}.json") != v for k, v in archive.items()):
            raise ValueError("Capture metadata changed during review")
        if plan is not None and (digest(cli) != row["cliSha256"] or digest(script) != row["scorer"] or any(
                digest(workspace / rel) != expected for rel, expected in row["fixtures"].items())):
            raise ValueError("Scorer inputs changed during review")
        issues = len(current["issues"])
        native_issues = len(current.get("nativeIssues", []))
        if proc.returncode != int(bool(issues or native_issues)):
            raise ValueError("Status disagrees with reported differences")
        row.update(exit=proc.returncode, archive=archive, report=digest(output / "report.json"),
                   cases=len(current["cases"]), images=len(pairs), issues=issues, nativeIssues=native_issues,
                   regions=sum(len(pair["regions"]) for pair in pairs))
    except (OSError, ValueError, TypeError, KeyError, RuntimeError, AttributeError) as exc:
        row["error"] = str(exc)
    return row


def archived(label, spec, base, folder):
    try:
        paths = ("cli", "renderer", "cwd", "reference", "native")
        if not isinstance(spec, dict) or set(spec) != {"suite", *paths, *METADATA} or spec["suite"] not in SUITES:
            raise ValueError("Invalid group or unsupported suite")
        if any(not isinstance(spec[k], str) or not spec[k].strip() for k in paths):
            raise ValueError("Missing input path")
        cli, workspace, reference, native = (
            (base / spec[k]).resolve(strict=True) for k in ("cli", "cwd", "reference", "native")
        )
        renderer = Path("git") if spec["renderer"] == "git" else (base / spec["renderer"]).resolve(strict=True)
        if renderer != Path("git") and not renderer.is_dir():
            raise ValueError("Invalid renderer path")
        if not cli.is_file() or not all(x.is_dir() for x in (workspace, reference, native)):
            raise ValueError("Invalid input path")
        pins = {k: spec[k].lower() for k in METADATA}
        row = check((spec["suite"], reference, native), cli, renderer, folder, (workspace, pins))
    except (OSError, ValueError, TypeError, AttributeError, RuntimeError) as exc:
        row = dict(suite="invalid", exit=2, error=str(exc))
    return dict(row, id=label)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    if not __debug__:
        parser.error("Run with Python assertions enabled")
    parser.add_argument("cli", type=Path, nargs="?")
    parser.add_argument("renderer", type=Path, nargs="?")
    parser.add_argument("--jobs", type=int, choices=(1, 2, 3, 4), default=2)
    parser.add_argument("--sha256", action="append", help="Expected SHA-256 of the manifest")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--manifest", type=Path, action="append", help="Review archived groups with separate tool identities and fixtures")
    mode.add_argument("--recheck", nargs=3, action="append",
                        metavar=("SUITE", "WEB", "NATIVE"),
                        help="Repeat for each saved suite. Choices are " + ", ".join(SUITES))
    args = parser.parse_args(argv)
    if args.manifest:
        if args.cli or args.renderer:
            parser.error("Set cli and renderer inside each group")
        if args.sha256 and len(args.sha256) != len(args.manifest):
            parser.error("Supply one --sha256 per manifest or omit all hashes")
        manifests = {}
        specs = {}
        try:
            for index, path in enumerate(args.manifest):
                manifest = path.resolve(strict=True)
                data = manifest.read_bytes()
                sha = hashlib.sha256(data).hexdigest()
                if args.sha256 and args.sha256[index].lower() != sha:
                    raise ValueError(f"Manifest hash mismatch for {path}")
                if manifests.setdefault(manifest, sha) != sha:
                    raise ValueError("Manifest changed while reading")
                record = json.loads(data, object_pairs_hook=unique)
                if not isinstance(record, dict) or set(record) != {"groups"}:
                    raise ValueError("Expected a groups object")
                items = record["groups"]
                if not isinstance(items, dict) or not items or not all(key.strip() for key in items):
                    raise ValueError("Expected nonempty named groups")
                for label, spec in items.items():
                    key = label if len(args.manifest) == 1 else f"{index}-{label}"
                    specs[key] = (manifest.parent, spec)
        except (OSError, ValueError, RuntimeError) as exc:
            parser.error(str(exc))
    elif not args.cli or not args.renderer or args.sha256 is not None:
        parser.error("--recheck requires CLI and RENDERER. --sha256 requires --manifest")
    jobs = {}
    for name, web, native in args.recheck or []:
        if name not in SUITES:
            parser.error(f"Unsupported comparison {name}")
        jobs[name, Path(web).resolve(), Path(native).resolve()] = None
    root = Path("target/rust")
    if args.manifest and root.resolve() != Path.cwd() / root:
        parser.error("Expected a local output directory")
    root.mkdir(parents=True, exist_ok=True)
    out = Path(tempfile.mkdtemp(dir=root, prefix="visual-review-")).resolve()
    print(out, flush=True)
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        if args.manifest:
            # Labels identify requests. Identical inputs with different labels
            # share one score, while a different hash always gets its own check.
            pending = {}
            requests = {}
            for i, (label, (base, spec)) in enumerate(specs.items()):
                identity = (base, json.dumps(spec, sort_keys=True))
                if identity not in pending:
                    pending[identity] = pool.submit(archived, label, spec, base, out / str(i))
                requests[label] = pending[identity]
            groups = []
            for label, future in requests.items():
                row = future.result()
                if row["id"] != label:
                    row = dict(row, id=label, reusedFrom=row["id"])
                groups.append(row)
        else:
            renderer = args.renderer if args.renderer == Path("git") else args.renderer.resolve()
            pending = [pool.submit(check, job, args.cli.resolve(), renderer, out / f"{i}-{job[0]}")
                       for i, job in enumerate(jobs)]
            groups = [future.result() for future in pending]
    for group in groups:
        print(group["suite"], group["exit"], group.get("error", group.get("output")))
    result = dict(groups=groups, exit=max(group["exit"] for group in groups))
    if args.manifest:
        result.update(manifests={str(p): sha for p, sha in manifests.items()}, scored=len(pending))
        try:
            if any(digest(p) != sha for p, sha in manifests.items()):
                raise ValueError("Manifest changed during review")
        except (OSError, ValueError) as exc:
            result.update(exit=2, error=str(exc))
    (out / "groups.json").write_text(json.dumps(result, indent=2), encoding="utf8")
    if result["exit"] != 2:
        # An archive contains each original only once. Keep distinct scorer
        # results above, even when two modes refer to the same saved directory.
        entries = {}
        replay = {}
        for i, group in enumerate(groups):
            native = group["native"]
            spec = {k: group[k] for k in ("suite", "native", "reference")}
            if args.manifest:
                spec.update({k: group[k] for k in ("cwd", "cli", "renderer")})
            else:
                spec.update(cwd=str(Path.cwd()), cli=str(args.cli.resolve()), renderer=str(renderer))
            replay[group.get("id", str(i))] = dict(spec, **group["archive"])
            entries.setdefault(native, dict(folder=native, **group["archive"]))
        archive = {f"{i}-{Path(key).name}": value for i, (key, value) in enumerate(entries.items())}
        (out / "replay.json").write_text(json.dumps({"groups": replay}, indent=2), encoding="utf8")
        (out / "archive.json").write_text(json.dumps({"groups": archive}, indent=2), encoding="utf8")
    return result["exit"]


if __name__ == "__main__":
    sys.exit(main())
