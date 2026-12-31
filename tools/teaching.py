"""Compare TeachingPopover on the Rust renderer with frozen Chromium states."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import tempfile

from PIL import Image, ImageChops

from context_matrix import themed_source
from context_regions import add_context_box, frame_regions

from ruvis_pin import run_matrix

if not __debug__:
    raise RuntimeError("Enable assertions")

ENTRIES = {"default": "App", "brand": "Brand", "navigation": "Steps", "count": "Count"}


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def edges(box):
    return box["x"], box["y"], box["x"]+box["width"], box["y"]+box["height"]


def footer_targets(nodes, box):
    if box["cls"] == "fui-TeachingPopoverCarouselFooterButton":
        return [n for n in nodes if n["role"] == "Button" and n["label"] == box["text"]]
    # The page-count div contains one interpolated text leaf. Measure the div,
    # not the shorter text line. Neither depends on the preceding button's size.
    leaf, = [n for n in nodes if n["role"] is None and n["label"] == box["text"]]
    return [n for n in nodes if n["template"] == leaf["template"] - 1
            and n["role"] is None and not n["label"]]


def prepare(root, reference, mode, replay):
    actions = [state["action"] for state in read(reference / "light-1.json")["states"]]
    assert len(actions) == {"--navigation":14,"--count":13}.get(mode,16)
    jobs = []
    references = {}

    for theme in ("light", "dark"):
        for scale in (1, 2):
            key = f"{theme}-{scale}"
            web = read(reference / f"{key}.json")
            assert web.get("scenario","--basic")==mode and web["version"] == "9.75.0" and len(web["states"]) == len(actions)
            assert [s["action"] for s in web["states"]] == actions
            references[key] = web["states"]
            steps = []
            for i, action in enumerate(actions):
                if isinstance(action,list):
                    steps.append({"pointerMove":action})
                elif action=="pick":
                    steps.extend([{k:actions[i-1]} for k in ("pointerDown","pointerUp")])
                elif i:
                    steps.append({"key":action})
                steps.append({"advanceMs": 32})
                steps.append({"tree": True})
                steps.append({"screenshot": (root / f"{key}-{i}.png").as_posix()})
            path = root / f"{key}.json"
            if replay:
                assert read(path) == steps, f"Changed scenario: {path}"
            else:
                path.write_text(json.dumps(steps, indent=2))
            jobs.append(dict(id=key, scale=scale, theme=theme, scenario=str(path), motion="reduce"))
    return jobs, references


def compare(key, scale, steps, *, mode, reference, root, out, states, report):
    metrics = report["cases"][key] = dict(steps=len(steps), maxEdge=0, boxes=0, frames=[], pixelCounts=[])
    trees = [step for step in steps if step["action"]=="tree"]
    assert len(trees) == len(states)

    def geometry(index, name, actual, expected):
        error = max(abs(a-b) for a,b in zip(edges(actual), edges(expected)))
        metrics["maxEdge"] = max(metrics["maxEdge"], error)
        metrics["boxes"] += 1
        if error > 1:
            report["issues"].append([key,index,name,"geometry",error])

    for i, state in enumerate(states):
        shot = f"{key}-{i}.png"
        assert state["hashes"] == [hashlib.sha256((reference/shot).read_bytes()).hexdigest()] * 5
        with Image.open(reference/shot) as a, Image.open(root/shot) as b:
            assert a.size == b.size == (560*scale,440*scale)
            r,g,b = ImageChops.difference(a.convert("RGB"), b.convert("RGB")).split()
        diff = ImageChops.lighter(ImageChops.lighter(r,g),b)
        regions = frame_regions(out, shot, diff)
        frame = {}
        metrics["frames"].append(frame)
        counts = {}
        metrics["pixelCounts"].append(counts)
        nodes = trees[i]["elements"]
        def check(name,actual,expected):
            if actual != expected:
                report["issues"].append([key,i,name,actual,expected])
        prefix = next(n["template"] for n in nodes if n["label"]=="History ")
        log = "".join(n["label"] or "" for n in sorted((n for n in nodes if n["template"] in (prefix,prefix+1,prefix+2)),key=lambda n:n["template"]))
        check("history",log,state["history"])
        opened = any(ax["role"] == "dialog" for ax in state["ax"])
        semantic = [n for n in nodes if n["role"]]
        check("focus",[n["label"] for n in semantic if n["focused"]],
              [n["name"] for n in state["ax"] if n["attrs"].get("focused")])
        check("expanded", [n["expanded"] for n in semantic if n["label"]=="Learn more"], [opened])
        check("modal",[n["ariaModal"] for n in semantic if n["role"]=="Dialog"],[True] if opened else [])
        check("tabs", sorted((n["label"],n["selected"]) for n in semantic if n["role"]=="Tab"),
              sorted((n["name"],n["attrs"]["selected"]) for n in state["ax"] if n["role"]=="tab"))
        for role in ("Button","Heading","Dialog","TabList","Tab"):
            names = sorted(n["label"] for n in semantic if n["role"]==role
                           and not (opened and n["label"] in ("Learn more","After")))
            check(role, names, sorted(n["name"] for n in state["ax"] if n["role"] == role.lower()))
        owner = next((n["template"] for n in semantic if n["role"] == "Dialog"),None)
        for index,box in enumerate(state["boxes"]):
            if not box["width"] or not box["height"]:
                continue
            name = f"{index}-{box['cls']}"
            x,y,r,bottom = edges(box)
            add_context_box(regions, name, scale, (x, y, r, bottom))
            if index==2:
                targets=[n for n in nodes if n["template"]==prefix-1]
            elif index < 2:
                label = ["Learn more","After",state["history"]][index]
                targets = [n for n in nodes if n["label"]==label and (index==2 or n["role"]=="Button")]
            elif box["cls"] in ("fui-TeachingPopoverCarouselFooterButton",
                                "fui-TeachingPopoverCarouselPageCount"):
                targets = footer_targets(nodes, box)
            else:
                # The arrow, header, body and footer follow the surface in template order.
                offset = [0,2,4,5,8,10,11,14,15,18][index-3] if index<13 else 0
                if mode in ("--count", "--navigation") and index >= 8:
                    if box["cls"] in ("fui-TeachingPopoverCarouselCard","fui-TeachingPopoverBody","fui-TeachingPopoverTitle"):
                        heading = next(n["template"] for n in semantic if n["role"]=="Heading")
                        offset = heading-owner-{"fui-TeachingPopoverCarouselCard":2,
                                                "fui-TeachingPopoverBody":1,"fui-TeachingPopoverTitle":0}[box["cls"]]
                    else:
                        offset = {8:10,14:26,16:30,17:31,18:32,19:33,20:34}[index]
                targets = [n for n in nodes if owner is not None and n["template"]==owner+offset]
            check(name+" count",len(targets),1)
            if targets:
                actual = targets[0]["bounds"]
                if box["cls"]=="arrow":
                    # getBoundingClientRect is a CSS transform of the layout box.
                    # Keep the separately snapped paint extent for raster diagnostics.
                    rect = targets[0]["layoutBounds"]
                    width = (rect["width"]+rect["height"])/(2**0.5)
                    frame["arrowPaintBounds"] = actual
                    actual = dict(x=rect["x"]+(rect["width"]-width)/2,
                                  y=rect["y"]+(rect["height"]-width)/2,
                                  width=width,height=width)
                geometry(i,name,actual,box)
        for name, region in regions.items():
            histogram = region.histogram()
            over = sum(histogram[9:])
            counts[name] = dict(exact=sum(histogram[1:]), total=region.width * region.height)
            frame[name] = [over, region.getextrema()[1]]
            if over > 0.01 * region.width * region.height:
                report["issues"].append([key,i,name,"pixels",over])


def suite(name, reference, out, *, saved=None, cli=None, renderer=None):
    """Run four profiles together, or use the same checks on an existing matrix."""
    root = saved if saved is not None else out
    mode = "--" + name
    jobs, references = prepare(root, reference, mode, saved is not None)
    cases, files = [], []
    # Older captures used the document theme. Preserve their original inputs on replay.
    legacy = saved is not None and (root / "matrix.json").exists()
    for theme in ([None] if legacy else ("light", "dark")):
        stem = f"{theme}-matrix" if theme else "matrix"
        matrix = root / f"{stem}.json"
        trace = root / f"{stem}.trace.json"
        group = jobs if legacy else [dict(job, theme="light") for job in jobs if job["theme"] == theme]
        if saved is None:
            matrix.write_text(json.dumps(group, indent=2))
            source = Path("examples/teaching/src") / f"{ENTRIES[name]}.rv"
            entry = themed_source(source, theme)
            proc = run_matrix(cli, renderer, "rufluent-teaching", matrix, trace, entry)
            (out / f"{stem}.stderr.log").write_bytes(proc.stderr)
            if proc.returncode:
                raise RuntimeError(f"Native matrix failed. See {out}")
        else:
            assert read(matrix) == group, f"Changed profiles: {matrix}"
        cases.extend(read(trace)["cases"])
        files.extend([matrix, trace])
    if saved is None:
        cli_hash = digest(cli)
    else:
        old = read(root / "report.json")
        cli_hash = old["cli"]
    assert [case["id"] for case in cases] == [job["id"] for job in jobs]
    report = {"cli": cli_hash, "cases": {}, "issues": []}
    frame_count = 0
    for job, case in zip(jobs, cases, strict=True):
        result = case["result"]
        assert case["exitCode"] == 0 and result["ok"] and not result["requiresVm"]
        assert result["behavior"] == "rust" and result["engine"] == "native"
        assert all(step["ok"] for step in result["steps"])
        key = job["id"]
        actions = read(root / f"{key}.json")
        assert all(step["action"] in action for step, action in zip(result["steps"], actions, strict=True))
        files.append(root / f"{key}.json")
        files.extend(root / f"{key}-{i}.png" for i in range(len(references[key])))
        frame_count += len(references[key])
        compare(key, job["scale"], result["steps"], mode=mode, reference=reference,
                root=root, out=out, states=references[key], report=report)
    (out / "report.json").write_text(json.dumps(report, indent=2))
    hashes = {path.name: digest(path) for path in files}
    inputs = {"cli": cli_hash, "files": hashes,
              "references": {key: digest(reference / f"{key}.json") for key in references}}
    if saved is not None:
        assert report == old, f"Changed measurements: {saved}"
        if (root / "capture.json").exists():
            assert read(root / "capture.json") == inputs, f"Changed files: {saved}"
    (out / "capture.json").write_text(json.dumps(inputs, indent=2))
    print(name, len(cases), "profiles,", frame_count, "frames,", len(report["issues"]), "issues", flush=True)
    return report


def main():
    if sys.argv[1:2] == ["--recheck"]:
        parser = argparse.ArgumentParser(description="Recheck one or more saved sets without compiling")
        parser.add_argument("--recheck", nargs=3, action="append", required=True,
                            metavar=("EXAMPLE", "WEB", "NATIVE"))
        args = parser.parse_args()
        groups = {}
        for name, web, native in args.recheck:
            if name != "guide" and name not in ENTRIES:
                parser.error("Expected one of guide, " + ", ".join(ENTRIES))
            groups[(name, Path(web).resolve(), Path(native).resolve())] = None
        out = Path(tempfile.mkdtemp(dir="target/rust", prefix="teaching-recheck-")).resolve()
        print(out, flush=True)
        results = []
        for index, (name, reference, root) in enumerate(groups):
            dest = out / f"{index}-{name}"
            dest.mkdir()
            entry = dict(name=name, reference=str(reference), capture=str(root),
                         output=str(dest), pinned=(root / "capture.json").is_file())
            results.append(entry)
            try:
                if name == "guide":
                    import gallery_guide
                    data = gallery_guide.review(root, reference, dest)
                    entry["issues"] = sum(len(case["issues"]) for case in data.values())
                    print(name, len(data), "profiles,", entry["issues"], "issues", flush=True)
                else:
                    report = suite(name, reference, dest, saved=root)
                    entry["issues"] = len(report["issues"])
            except (OSError, ValueError, AssertionError, KeyError, IndexError, TypeError, StopIteration) as exc:
                entry["error"] = f"{type(exc).__name__}: {exc}"
                print(f"{root} {entry['error']}", file=sys.stderr, flush=True)
        (out / "groups.json").write_text(json.dumps(results, indent=2))
        if any("error" in group for group in results):
            return 2
        return int(any(group["issues"] for group in results))
    if len(sys.argv) != 5 or sys.argv[4] not in {"--"+name for name in ENTRIES}:
        raise SystemExit("Usage: teaching.py CLI RENDERER WEB --default|--brand|--navigation|--count or --recheck EXAMPLE WEB NATIVE ...")
    cli, renderer, reference = map(Path, sys.argv[1:4])
    name = sys.argv[4][2:]
    out = Path(tempfile.mkdtemp(dir="target/rust", prefix=f"teaching-{name}-")).resolve()
    print(out, flush=True)
    report = suite(name, reference, out, cli=cli, renderer=renderer)
    return int(bool(report["issues"]))


if __name__ == "__main__":
    raise SystemExit(main())
