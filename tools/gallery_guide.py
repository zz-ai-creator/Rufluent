"""Check the Gallery's two-step review guide against the React keyboard trace."""
from pathlib import Path
import hashlib
import json
import sys
from PIL import Image, ImageChops

def read(path):
    return json.loads(path.read_bytes())

def check(root, reference, output=None):
    if output is None:
        output = root
    report = {}
    diff_root = output / "diff"
    diff_root.mkdir()
    trace = read(root / "trace.json")
    assert [c["id"] for c in trace["cases"]] == ["light-1","light-2","dark-1","dark-2"]
    for case in trace["cases"]:
        key = case["id"]
        scale = int(key[-1])
        result = case["result"]
        assert case["exitCode"] == 0 and result["ok"] and not result["requiresVm"]
        assert result["behavior"] == "rust" and result["engine"] == "native"
        ref = read(reference / (key + ".json"))
        assert ref["version"] == "9.75.0" and ref["browser"].startswith("159.")
        states = ref["states"]
        steps = result["steps"]
        assert len(steps) == 69 and all(s["ok"] for s in steps)
        commands = read(root / key / "actions.json")
        assert [s["key"] for s in commands if "key" in s] == [s["action"] for s in states[2:]]
        for step, cmd in zip(steps, commands, strict=True):
            assert step["action"] in cmd
        assert [s["action"] for s in steps] == ["click"] * 5 + ["focus", "advanceMs", "tree", "screenshot"] + ["key", "advanceMs", "tree", "screenshot"] * 15
        trees = [step["elements"] for step in result["steps"] if step["action"] == "tree"]
        assert len(trees) == 16 and len(states) == 17
        issues, frames = [], []
        report[key] = dict(issues=issues, frames=frames)
        for i,(nodes,state) in enumerate(zip(trees, states[1:],strict=True),1):
            def expect(name, actual, expected):
                if actual != expected:
                    issues.append([i,name,actual,expected])
            def by(role,label):
                matches = [n for n in nodes if n["role"] == role and n["label"] == label]
                expect(label+" count",len(matches),1)
                return matches[0] if matches else None
            shot = reference / f"{key}-{i}.png"
            assert state["hashes"] == [hashlib.sha256(shot.read_bytes()).hexdigest()] * 5
            frame = {}
            frames.append(frame)
            expect("focus",[n["label"] for n in nodes if n["focused"]],[state["active"]])
            opened = any(n["role"]=="dialog" for n in state["ax"])
            trigger = by("Button","How to prepare")
            if trigger:
                expect("expanded",trigger["expanded"],opened)
            tab_names = ["Invitation step","Agenda step"]
            actual = {n["label"]:n["selected"] for n in nodes if n["role"]=="Tab" and n["label"] in tab_names}
            expected = {n["name"]:n["attrs"]["selected"] for n in state["ax"] if n["role"]=="tab"}
            expect("tabs",actual,expected)
            expect("tab count", sum(n["role"] == "Tab" and n["label"] in tab_names for n in nodes), len(expected))
            assert len(expected) == (2 if opened else 0)
            if not opened:
                expect("closed",any(n["role"]=="Dialog" and n["label"]=="Review guide" for n in nodes),False)
                continue
            dialog = by("Dialog","Review guide")
            if not dialog:
                continue
            expect("modal",dialog["ariaModal"],next(n["attrs"]["modal"] for n in state["ax"] if n["role"]=="dialog"))
            for n in state["ax"]:
                if n["role"] in ("heading","button"):
                    by(n["role"].title(),n["name"])
            web = next(b for b in state["boxes"] if b["cls"]=="fui-PopoverSurface")
            surface = dialog["layoutBounds"]
            frame["surface"] = surface
            frame["geometry"] = {}
            frame["exact"] = {}
            frame["fills"] = {}
            # Identify the containers by their positions in the rendered subtree.
            nav = by("TabList", "Preparation steps")
            if not nav:
                continue
            pivot = nodes.index(nav)
            def container(rows):
                return next((n for n in rows if n["type"] == "div" and not n["role"]), None)
            footer = container(reversed(nodes[:pivot]))
            count = container(nodes[pivot + 1:])
            assert footer and count
            # The header and footer share one popover. A two-pixel shift of the
            # small icon can pass the threshold for the whole header.
            body = nodes[nodes.index(dialog):pivot]
            glyph, = [j for j, node in enumerate(body)
                      if node["type"] == "span" and node["text"] == "i"]
            header, icon, letter, title, dismiss = body[glyph-2:glyph+3]
            assert header["type"] == "div" and icon["type"] == "span"
            assert icon["accessibilityHidden"] and letter["accessibilityHidden"]
            assert not icon["role"] and not letter["role"]
            expect("guide heading", title["text"], "Before the meeting")
            expect("guide dismissal", dismiss["label"], "Dismiss review guide")
            header_items = {
                "fui-TeachingPopoverHeader": header,
                "fui-TeachingPopoverHeader__icon": icon,
                "fui-TeachingPopoverHeader__dismissButton": dismiss,
            }
            button_labels = [box["text"] for box in state["boxes"]
                             if box["cls"] == "fui-TeachingPopoverCarouselFooterButton"]
            assert len(button_labels) == 2
            (diff_root / key).mkdir(exist_ok=True)
            with Image.open(shot) as a, Image.open(root / key / f"{i}.png") as b:
                for box in state["boxes"]:
                    if box["cls"] not in (*header_items, "fui-TeachingPopoverCarouselFooter","fui-TeachingPopoverCarouselNav","fui-TeachingPopoverCarouselNavButton","fui-TeachingPopoverCarouselPageCount","fui-TeachingPopoverCarouselFooterButton"):
                        continue
                    button = box["cls"] == "fui-TeachingPopoverCarouselFooterButton"
                    label = box["text"] if button else box["label"] or box["cls"]
                    dx,dy = surface["x"]-web["x"],surface["y"]-web["y"]
                    x,y = box["x"],box["y"]
                    coords = (x-4,y-4,x+box["width"]+4,y+box["height"]+4)
                    if box["cls"] in header_items:
                        label = box["cls"]
                        item = header_items[label]
                    elif button:
                        item = by("Button", label)
                    elif label == "fui-TeachingPopoverCarouselFooter":
                        item = footer
                    elif label == "fui-TeachingPopoverCarouselPageCount":
                        item = count
                        expect("page count", nodes[nodes.index(count)+1]["text"], box["text"])
                    else:
                        item = by("Tab", label) if label in tab_names else nav
                    if item:
                        r = item["layoutBounds"]
                        errors = [r["x"] - x - dx, r["y"] - y - dy]
                        errors += [errors[0]+r["width"]-box["width"], errors[1]+r["height"]-box["height"]]
                        frame["geometry"][label] = errors
                        if max(map(abs, errors)) > 1:
                            issues.append([i, label, "geometry", errors])
                    loc = tuple(round(v*scale) for v in coords)
                    offset = (round(dx*scale),round(dy*scale))*2
                    native = tuple(v+off for v,off in zip(loc,offset))
                    assert 0<=native[0]<native[2]<=b.width and 0<=native[1]<native[3]<=b.height
                    r,g,bl=ImageChops.difference(a.crop(loc).convert("RGB"),b.crop(native).convert("RGB")).split()
                    diff=ImageChops.lighter(ImageChops.lighter(r,g),bl)
                    histogram = diff.histogram()
                    over = sum(histogram[9:])
                    frame["exact"][label] = sum(histogram[1:])
                    if item is footer:
                        diff.save(diff_root / key / f"{i}.png")
                    if button:
                        # Sample inside the padding, away from the focus ring and label.
                        fill = max(diff.getpixel((round(u * scale), round((4 + box["height"]/2) * scale)))
                                   for u in (14, box["width"] - 6))
                        frame["fills"][label] = fill
                        if fill > 1:
                            issues.append([i, label, "fill", fill])
                    frame[label] = [over,diff.getextrema()[1],diff.width*diff.height]
                    if over>.01*diff.width*diff.height:
                        issues.append([i,label,"pixels",over])
            assert set(frame) == {"surface", "geometry", "exact", "fills", *header_items, *button_labels, "fui-TeachingPopoverCarouselFooter",
                                  "Preparation steps", "Invitation step", "Agenda step",
                                  "fui-TeachingPopoverCarouselPageCount"}
    return report


def prepare(root, reference, scenario, *, replay=False):
    commands = read(scenario)
    start = next(i for i, cmd in enumerate(commands) if "key" in cmd)
    setup = commands[:start]
    assert setup[-1] == {"focus": "How to prepare"}
    keys = [cmd["key"] for cmd in commands if "key" in cmd]
    jobs = []
    if not replay:
        root.mkdir()
    for theme in ("light", "dark"):
        for scale in (1, 2):
            key = f"{theme}-{scale}"
            dest = root / key
            if not replay:
                dest.mkdir()
            ref = read(reference / (key + ".json"))
            assert ref["version"] == "9.75.0" and ref["browser"].startswith("159.")
            assert [s["action"] for s in ref["states"]] == ["start", "Tab", *keys]
            actions = list(setup)
            for i, state in enumerate(ref["states"]):
                shot = reference / f"{key}-{i}.png"
                assert state["hashes"] == [hashlib.sha256(shot.read_bytes()).hexdigest()] * 5
                if i == 0:
                    continue
                if i > 1:
                    actions.append({"key": state["action"]})
                actions.extend([{"advanceMs": 500}, {"tree": True},
                                {"screenshot": (dest / f"{i}.png").resolve().as_posix()}])
            path = dest / "actions.json"
            if replay:
                assert read(path) == actions, f"Changed guide actions: {path}"
            else:
                path.write_bytes(json.dumps(actions, indent=2).encode())
            jobs.append(dict(id=key, scale=scale, theme=theme, scenario=str(path.resolve()), motion="reduce"))
    matrix = root / "matrix.json"
    if replay:
        assert read(matrix) == jobs, f"Changed guide profiles: {matrix}"
    else:
        matrix.write_bytes(json.dumps(jobs, indent=2).encode())


def review(root, reference, output, scenario=Path("apps/gallery/guide.json")):
    """Check the complete matrix. Reuse the saved trees and all crops from each frame."""
    prepare(root, reference, scenario, replay=True)
    data = check(root, reference, output)
    sources = [root / "matrix.json", root / "trace.json"]
    for key in data:
        sources.append(root / key / "actions.json")
        sources.extend(root / key / f"{i}.png" for i in range(1, 17))
    capture = {
        "files": {f.relative_to(root).as_posix(): hashlib.sha256(f.read_bytes()).hexdigest()
                  for f in sources},
        "references": {key: hashlib.sha256((reference / f"{key}.json").read_bytes()).hexdigest()
                       for key in data},
    }
    if output != root:
        if (root / "capture.json").exists():
            assert read(root / "capture.json") == capture, f"Changed files: {root}"
            assert read(root / "report.json") == data, f"Changed measurements: {root}"
        else:
            # Earlier reports cover only the footer. Retain every original measurement.
            old = read(root / "report.json")
            assert old.keys() == data.keys()
            for key, case in old.items():
                for before, after in zip(case["frames"], data[key]["frames"], strict=True):
                    for label, value in before.items():
                        if label in ("geometry", "exact"):
                            assert all(after[label][name] == metric for name, metric in value.items())
                        else:
                            assert after[label] == value
                assert all(issue in data[key]["issues"] for issue in case["issues"])
    for name, report in (("report", data), ("capture", capture)):
        with (output / f"{name}.json").open("x", encoding="utf8") as stream:
            json.dump(report, stream, indent=2)
    return data


if __name__ == "__main__":
    import argparse
    if not __debug__:
        raise RuntimeError("Enable assertions")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("prepare", "check", "recheck"))
    parser.add_argument("root", type=Path)
    parser.add_argument("reference", type=Path)
    parser.add_argument("--scenario", type=Path, default=Path("apps/gallery/guide.json"))
    args = parser.parse_args()
    if not args.root.resolve().is_relative_to(Path("target/rust").resolve()):
        parser.error("Choose a new directory under target/rust for native output.")
    if args.mode == "prepare":
        prepare(args.root, args.reference, args.scenario)
    else:
        output = args.root
        if args.mode == "recheck":
            import tempfile
            output = Path(tempfile.mkdtemp(dir="target/rust", prefix="guide-recheck-"))
            print(output, flush=True)
        data = review(args.root, args.reference, output, args.scenario)
        print({k: len(v["issues"]) for k, v in data.items()})
        sys.exit(int(any(v["issues"] for v in data.values())))
