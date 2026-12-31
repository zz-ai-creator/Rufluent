"""Compare DataGrid on the Rust renderer with frozen Chromium states."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile

from PIL import Image, ImageChops

from context_matrix import themed_source
from ruvis_pin import run_matrix

if not __debug__:
    raise RuntimeError("Enable assertions")

cli, renderer, reference = map(Path, sys.argv[1:4])
flags = sys.argv[4:]
separate_clicks = flags[-1:] == ["--separate-clicks"]
if separate_clicks:
    flags.pop()
intrinsic = flags == ["--intrinsic"]
narrow = flags == ["--narrow"]
small = flags == ["--small"]
extra = flags == ["--extra-small"]
multiple = flags == ["--multiselect"]
single = flags == ["--single"]
controlled = flags == ["--controlled"]
selectable = multiple or single or controlled
if separate_clicks and not selectable:
    raise SystemExit("--separate-clicks requires a selection scenario")
sort_entries = {"--sort": "Sort", "--sort-initial": "SortInitial", "--sort-locked": "SortLocked",
                "--sort-accepted": "SortAccepted"}
sorting = len(flags) == 1 and flags[0] in sort_entries
assert sorting or selectable or intrinsic or narrow or small or extra or not flags
out = Path(tempfile.mkdtemp(dir="target/rust", prefix=f"datagrid-{flags[0][2:]}-" if sorting else "datagrid-controlled-" if controlled else "datagrid-multiple-" if multiple else "datagrid-single-" if single else "datagrid-small-" if small else "datagrid-extra-small-" if extra else "datagrid-narrow-" if narrow else "datagrid-intrinsic-" if intrinsic else "datagrids-")).resolve()
print(out, flush=True)
report = {"cli": hashlib.sha256(cli.read_bytes()).hexdigest(), "cases": {}, "issues": []}
if separate_clicks:
    report["input"] = "independent-clicks"
actions = ["start","Tab","Tab","ArrowRight","ArrowDown","ArrowDown","ArrowRight","ArrowRight","Home","End","Control+Home","Control+End","ArrowUp","ArrowLeft","Enter","Space","Tab","Shift+Tab",[100,125],"down","up",[390,177],"down","up",[636,410],"ArrowUp","Shift+Tab"]
if small or extra:
    actions[18] = [100, 118 if small else 112]
    actions[21] = [390, 153 if small else 136]
if selectable:
    actions = ["start","Tab","Tab","Space","ArrowRight","ArrowDown","Space","ArrowDown","Space","Enter","ArrowLeft","Space","Tab","Shift+Tab",[42,123],"down","up",[340,172],"down","up",[42,84],"down","up",[42,84],"down","up",[630,390]]
if sorting:
    actions = ["start","Tab","Tab","Enter","Space","ArrowRight","Space","ArrowRight","Enter","ArrowDown","ArrowUp","Home","End","Control+Home","Tab","Shift+Tab",[100,84],"down","up",[300,84],"down","up",[520,84],"down","up",[630,390],"Tab","Shift+Tab"]
jobs = []
references = {}


def edges(box):
    return box["x"], box["y"], box["x"]+box["width"], box["y"]+box["height"]


for theme in ("light", "dark"):
    for scale in (1, 2):
        key = f"{theme}-{scale}"
        web = json.loads((reference / f"{key}.json").read_bytes())
        assert web["version"] == "9.75.0" and len(web["states"]) == len(actions)
        assert [s["action"] for s in web["states"]] == actions
        references[key] = web["states"]
        steps = []
        last_release = None
        for i, state in enumerate(web["states"]):
            action = actions[i]
            if isinstance(action,list): steps.append({"pointerMove":action})
            elif action in ("down","up"):
                pos = actions[i-1 if action=="down" else i-2]
                # The reference issues separate presses with clickCount=1. Keep
                # the original schedule by default and test this explicitly in
                # a second run, outside the Windows double-click window.
                if separate_clicks and action == "down" and pos == last_release:
                    steps.append({"advanceMs": 5001})
                if action == "up":
                    last_release = pos
                steps.append({"pointerDown" if action=="down" else "pointerUp":pos})
            elif i: steps.append({"key":action})
            steps.append({"advanceMs": 32})
            steps.append({"tree": True})
            steps.append({"screenshot": (out / f"{key}-{i}.png").as_posix()})
        path = out / f"{key}.json"
        path.write_text(json.dumps(steps, indent=2))
        # The React provider owns the grid colors. The surrounding document stays light.
        jobs.append(dict(id=key, scale=scale, theme="light", scenario=str(path), motion="reduce"))


def run(matrix, name, *entry):
    path = out / f"{name}.json"
    path.write_text(json.dumps(matrix, indent=2))
    proc = run_matrix(cli, renderer, "rufluent-datagrids", path, out / f"{name}.trace.json", *entry)
    data = json.loads(proc.stdout)
    assert "cases" in data, data.get("diagnostics",out)
    assert [c["id"] for c in data["cases"]] == [j["id"] for j in matrix]
    assert not proc.returncode, out
    for case in data["cases"]:
        result = case["result"]
        assert case["exitCode"] == 0 and result["ok"] and not result["requiresVm"]
        assert result["behavior"] == "rust" and all(s["ok"] for s in result["steps"])
        yield result["steps"]


def compare(key, scale, steps):
    metrics = report["cases"][key] = dict(steps=len(steps), maxEdge=0, boxes=0, frames=[])
    trees = [step for step in steps if step["action"]=="tree"]
    assert len(trees) == len(actions)
    initial_rows = None
    if sorting:
        assert len(steps) == 4 * len(actions) - 1

    def geometry(index, name, actual, expected):
        error = max(abs(a-b) for a,b in zip(edges(actual), edges(expected)))
        metrics["maxEdge"] = max(metrics["maxEdge"], error)
        metrics["boxes"] += 1
        if error > 1:
            report["issues"].append([key,index,name,"geometry",error])

    for i, state in enumerate(references[key]):
        shot = f"{key}-{i}.png"
        assert state["hashes"] == [hashlib.sha256((reference/shot).read_bytes()).hexdigest()] * 5
        with Image.open(reference/shot) as a, Image.open(out/shot) as b:
            assert a.size == b.size == (640*scale,420*scale)
            r,g,b = ImageChops.difference(a.convert("RGB"), b.convert("RGB")).split()
        diff = ImageChops.lighter(ImageChops.lighter(r,g),b)
        regions = {"viewport": diff}
        frame = {}
        metrics["frames"].append(frame)
        nodes = trees[i]["elements"]
        def check(name, actual, expected):
            if actual != expected:
                report["issues"].append([key,i,name,actual,expected])
        if selectable or sorting:
            check("history",[n["label"] for n in nodes if (n["label"] or "").startswith("Requests ")],[state["history"]])
        if sorting:
            check("focus role", [(n["role"] or "").lower() for n in nodes if n["focused"]],
                  [state["focusRole"]] if state["focusRole"] else [])
        expected_focus = state.get("activeLabel") or state["focus"]
        check("focus", [n["label"] for n in nodes if n["focused"]], [expected_focus] if expected_focus else [])
        for role in ("Button","Grid","RowGroup","Row","ColumnHeader","GridCell","Checkbox","Radio"):
            native=sorted([n for n in nodes if n["role"]==role], key=lambda n:(n["layoutBounds"]["y"],n["layoutBounds"]["x"]))
            if role in ("GridCell","ColumnHeader"):
                native.sort(key=lambda n:(n["rowIndex"],n["columnIndex"]))
            web=[n for n in state["ax"] if n["role"]==role.lower()]
            boxes=[b for b in state["boxes"] if b["role"]==role.lower()]
            if sorting and role=="Button":
                # CDP lists the two outer buttons before the nested sort controls.
                names = ["Before", *(b["text"] for b in boxes), "After"]
                assert sorted(n["name"] for n in web) == sorted(names)
                web.sort(key=lambda n: names.index(n["name"]))
            check(role+" names",[n["label"] for n in native],[n["name"] for n in web])
            for flag in ("focused","disabled"):
                check(role+" "+flag,[n[flag] for n in native],[n["attrs"].get(flag,False) for n in web])
            if role=="Button":
                if not sorting:
                    continue
                # Only grid descendants have DOM boxes in datagrid.cjs.
                native = native[1:-1]
            if sorting and role=="ColumnHeader":
                check("ariaSort", [n["ariaSort"] for n in native], [b["sort"] for b in boxes])
            if sorting and role=="GridCell":
                check("order", [n["label"] for n in native if n["columnIndex"] == 0], state["order"])
            if role=="Grid":
                check("grid dimensions",[(n["rowCount"],n["columnCount"]) for n in native],[(4,4 if selectable else 3)])
            if role=="Row":
                check("row indices",[n["rowIndex"] for n in native],list(range(4)))
                if sorting:
                    # Row identity follows the keyed DOM node, independent of its current index.
                    ids = [n["id"] for n in native[1:]]
                    if initial_rows is None:
                        initial_rows = ids
                    check("unique row ids", len(set(ids)), 3)
                    check("rowIds", [initial_rows.index(x) if x in initial_rows else -1 for x in ids],
                          state["rowIds"])
            if role in ("GridCell","ColumnHeader"):
                offset = int(selectable)
                coordinates = ([(0,c) for c in range(offset,3+offset)] if role=="ColumnHeader" else
                               ([(0,0)] if selectable else []) + [(r,c) for r in range(1,4) for c in range(3+offset)])
                check(role+" coordinates",[(n["rowIndex"],n["columnIndex"]) for n in native],coordinates)
            if role in ("Row","GridCell","ColumnHeader"):
                check(role+" selected",[n["selected"] for n in native],[n["attrs"].get("selected") for n in web])
            if role in ("Checkbox","Radio"):
                check(role+" checked",[n["checked"] for n in native],
                      [{"true":True,"false":False,"mixed":"mixed"}[n["attrs"]["checked"]] for n in web])
            check(role,len(native),len(boxes))
            for j,(node,box) in enumerate(zip(native,boxes)):
                label=f"{j}-{box['cls']}"
                geometry(i,label,node["layoutBounds"],box)
                if not box["height"]: continue
                regions[label] = diff.crop(tuple(round(n*scale) for n in edges(box)))
        for name, region in regions.items():
            over = sum(region.histogram()[9:])
            frame[name] = [over, region.getextrema()[1]]
            if over > 0.01 * region.width * region.height:
                report["issues"].append([key,i,name,"pixels",over])
    (out/"report.json").write_text(json.dumps(report,indent=2))
    print(key,metrics["steps"],metrics["maxEdge"],len(report["issues"]),flush=True)


fixture = "Controlled" if controlled else "Multiple" if multiple else "Single" if single else "Intrinsic" if intrinsic else "Narrow" if narrow else "Small" if small else "ExtraSmall" if extra else ""
if sorting:
    fixture = sort_entries[flags[0]]
source = Path("examples/datagrids/src") / ((fixture or "App") + ".rv")
for theme in ("light", "dark"):
    if sorting:
        provider = themed_source(source.with_name("SortFiles.rv"), theme, [source.name, "FileRow.rv"])
        entry = Path(provider).with_name(source.name)
    else:
        entry = Path(themed_source(source, theme))
    report.setdefault("providers", {})[theme] = hashlib.sha256(
        (entry.with_name("SortFiles.rv") if sorting else entry).read_bytes()
    ).hexdigest()
    group = [job for job in jobs if job["id"].startswith(theme + "-")]
    for job, steps in zip(group, run(group, theme, entry), strict=True):
        compare(job["id"], job["scale"], steps)
sys.exit(int(bool(report["issues"])))
