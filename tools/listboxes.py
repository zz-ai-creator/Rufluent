"""Compare Listbox on the Rust renderer with frozen Chromium states."""
import argparse
import json
from pathlib import Path

from PIL import Image, ImageChops

from context_matrix import themed_source
from gallery_regions import collect
from visual_archive import unique
from visual_matrix import VisualMatrix, digest


if not __debug__:
    raise RuntimeError("Enable assertions")

actions = ['start','Tab','Tab','ArrowDown','Enter','ArrowDown','Space','Home','Enter','End','ArrowDown','PageUp','PageDown','Tab','Space','ArrowDown','Enter','End','Space','Tab','Shift+Tab',[90,150],'pick',[90,181],'pick',[90,295],'pick',[90,330],'pick']


def read(path):
    return json.loads(path.read_bytes(), object_pairs_hook=unique)


def edges(box):
    return box["x"], box["y"], box["x"]+box["width"], box["y"]+box["height"]


def plan(reference, out):
    for theme in ("light", "dark"):
        for scale in (1, 2):
            key = f"{theme}-{scale}"
            web = read(reference / f"{key}.json")
            assert web["version"] == "9.75.0" and len(web["states"]) == len(actions)
            assert [s["action"] for s in web["states"]] == actions
            steps = []
            for i, state in enumerate(web["states"]):
                action = actions[i]
                if isinstance(action,list): steps.append({"pointerMove":action})
                elif action=="pick":
                    steps.extend([{k:actions[i-1]} for k in ("pointerDown","pointerUp")])
                elif i: steps.append({"key":action})
                steps.append({"advanceMs": 32})
                steps.append({"tree": True})
                steps.append({"screenshot": (out / f"{key}-{i}.png").as_posix()})
            yield key, theme, scale, web["states"], steps


def score_pixels(web, native, scale, regions):
    with Image.open(web) as a, Image.open(native) as b:
        assert a.format == b.format == "PNG"
        assert a.size == b.size == (480*scale, 520*scale)
        r, g, b = ImageChops.difference(a.convert("RGB"), b.convert("RGB")).split()
    diff = ImageChops.lighter(ImageChops.lighter(r, g), b)
    frame, failures = {}, []
    for name, rect in regions.items():
        region = diff if rect is None else diff.crop(rect)
        over = sum(region.histogram()[9:])
        frame[name] = [over, region.getextrema()[1]]
        if over > 0.01 * region.width * region.height:
            failures.append((name, over))
    return frame, failures


def compare(key, scale, steps, states, reference, out, report, pairs, variant, cache=None):
    metrics = report["cases"][key] = dict(steps=len(steps), maxEdge=0, boxes=0, frames=[])
    trees = [step for step in steps if step["action"]=="tree"]
    assert len(trees) == len(actions)

    def geometry(index, name, actual, expected):
        error = max(abs(a-b) for a,b in zip(edges(actual), edges(expected)))
        metrics["maxEdge"] = max(metrics["maxEdge"], error)
        metrics["boxes"] += 1
        if error > 1:
            report["issues"].append([key,index,name,"geometry",error])

    for i, state in enumerate(states):
        shot = f"{key}-{i}.png"
        web_hash = digest(reference/shot)
        assert state["hashes"] == [web_hash] * 5
        # Keep the unpadded original scoring regions. The manifest supports a
        # separate gallery_pixels review using the same two saved images.
        boxes, skipped = collect(state, 480*scale, 520*scale, scale)
        assert boxes and not skipped, (key, i, skipped)
        pairs.append(dict(id=f"rufluent-listboxes/{variant}/{shot}",
                          web=str((reference / shot).resolve()), native=str(out / shot),
                          scale=scale, regions=boxes,
                          state=str((reference / f"{key}.json").resolve()) + f"#/states/{i}/hashes"))
        regions = {"viewport": None}
        nodes = trees[i]["elements"]
        def by_role(*roles):
            # Focus outlines can promote the painted row. Use the vertical order
            # for this single column fixture, never a label as the row key.
            return sorted([n for n in nodes if n["role"] in roles],key=lambda n:n["layoutBounds"]["y"])
        def check(name,actual,expected):
            if actual != expected:
                report["issues"].append([key,i,name,actual,expected])
        check("history",[n["label"] for n in nodes if (n["label"] or "").startswith("History ")],[state["history"]])
        for role in ("Button","Group","Menu","ListBox","Option","MenuItemCheckbox"):
            native=by_role(role)
            web=[n for n in state["ax"] if n["role"]==role.lower()]
            check(role+" names",[n["label"] or "" for n in native],[n["name"] for n in web])
            for flag in ("focused","disabled"):
                check(role+" "+flag,[n[flag] for n in native],[n["attrs"].get(flag,False) for n in web])
            if role=="Option":
                check("selected",[n["selected"] for n in native],[n["attrs"]["selected"] for n in web])
            if role=="MenuItemCheckbox":
                check("checked",[n["checked"] for n in native],[n["attrs"]["checked"]=="true" for n in web])
        parents = by_role("ListBox","Menu")
        options = by_role("Option","MenuItemCheckbox")
        check("active descendant",[n["activeDescendant"].rsplit("-",1)[-1] if n["activeDescendant"] else None for n in parents],
              [s[0] if s else None for s in state["desc"]])
        marks = [nodes[nodes.index(n)+1] for n in options]
        labels = [nodes[nodes.index(n)+1] for n in by_role("Group")]
        for cls,children in [("fui-Listbox",parents),("fui-OptionGroup",by_role("Group")),
                             ("fui-OptionGroup__label",labels),("fui-Option",options),("fui-Option__checkIcon",marks)]:
            boxes=[b for b in state["boxes"] if b["cls"]==cls]
            check(cls,len(children),len(boxes))
            for j,(node,box) in enumerate(zip(children,boxes)):
                label=f"{j}-{cls}"
                geometry(i,label,node["layoutBounds"],box)
                regions[label] = tuple(round(n*scale) for n in edges(box))
        # Only reuse image measurements. Each tree and its AX and layout assertions
        # above are checked even when two shots have exactly the same pixels.
        if cache is None:
            frame, failures = score_pixels(reference/shot, out/shot, scale, regions)
        else:
            pair = (web_hash, digest(out/shot), scale, tuple(regions.items()))
            if pair not in cache:
                cache[pair] = score_pixels(reference/shot, out/shot, scale, regions)
            frame, failures = cache[pair]
        metrics["frames"].append(frame)
        report["issues"].extend([key, i, name, "pixels", over] for name, over in failures)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("cli")
    parser.add_argument("renderer")
    parser.add_argument("reference")
    parser.add_argument("--controlled", action="store_true")
    parser.add_argument("--system-theme", action="store_true",
                        help="Use OS appearance for the whole document (legacy matrix)")
    parser.add_argument("--recheck", type=Path, help="Recheck a VisualMatrix receipt. For older data use listbox_batch.py.")
    args = parser.parse_args(argv)
    root = Path.cwd() / "target/rust"
    if root.resolve() != root or any(root.is_relative_to(Path(p).resolve())
                                     for p in (args.reference, args.recheck) if p):
        parser.error("Unexpected output path")
    options = [args.cli, args.renderer, args.reference]
    if args.recheck:
        options.extend(["--recheck", str(args.recheck)])
        provider = read(args.recheck / "report.json").get("providerTheme")
        if provider and args.system_theme:
            parser.error("A provider receipt cannot be rechecked as a system theme")
        return run(args, options, provider)
    if args.system_theme:
        return run(args, options, None)
    # React mounts the themed Provider in a light document. Keep one
    # verified source and receipt per theme, including both scale factors.
    return max(run(args, options, theme) for theme in ("light", "dark"))


def run(args, options, provider):
    matrix = VisualMatrix("listboxes", options)
    variant = "controlled" if args.controlled else "default"
    entry = Path("examples/listboxes/src/Controlled.rv") if args.controlled else None
    reference = matrix.args.reference
    profiles = list(plan(reference, matrix.root))
    if provider is not None:
        entry = Path(themed_source(entry or Path("examples/listboxes/src/App.rv"), provider))
        profiles = [row for row in profiles if row[1] == provider]
        assert len(profiles) == 2
        matrix.report["providerTheme"] = provider
    matrix.report["reference"] = {key: digest(reference / f"{key}.json") for key, *_ in profiles}
    if args.recheck:
        assert read(matrix.root / "report.json")["reference"] == matrix.report["reference"]
    for key, theme, scale, _, commands in profiles:
        matrix.add(key, "light" if provider else theme, scale, commands, "reduce")
    results = matrix.run(source=entry)
    if args.controlled and args.recheck:
        alias = matrix.root / "matrix.trace.json"
        if alias.resolve() != alias or not alias.is_file() or digest(alias) != digest(matrix.root / "trace.json"):
            raise ValueError("Missing or inconsistent alternate trace")
    if args.controlled and not args.recheck:
        # Preserve the old trace path for existing offline consumers.
        with (matrix.out / "matrix.trace.json").open("xb") as alias:
            alias.write((matrix.out / "trace.json").read_bytes())
    for key, _, scale, states, commands in profiles:
        data = results[key]
        assert data["behavior"] == "rust" and not data["requiresVm"]
        for command, step in zip(commands, data["steps"], strict=True):
            assert step["ok"] and list(command) == [step["action"]]
        compare(key, scale, data["steps"], states, reference, matrix.root, matrix.report, matrix.pairs, variant)
        print(key, len(commands), matrix.report["cases"][key]["maxEdge"], len(matrix.report["issues"]), flush=True)
    matrix.finish()
    return int(bool(matrix.report["issues"]))


if __name__ == "__main__":
    raise SystemExit(main())
