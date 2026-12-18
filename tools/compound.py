"""Compare Fluent CompoundButton geometry, paint, activation and focus."""
from pathlib import Path
import json
import re
import sys

from PIL import Image, ImageChops
from evidence import digest
import preview

cli, renderer, engine = sys.argv[1:]
root = Path("target/compound")
entry = Path("examples/compound/App.ruvue")
ref = Path("target/compound/compound-react.json")
web = json.loads(ref.read_bytes())
assert web["version"] == "9.75.0" and set(web["cases"]) == {"light-1","light-2","dark-1","dark-2"}
sources = [entry,Path("crates/rufluent/components/button.css"),Path("crates/rufluent/components/RCompoundButton.ruvue"),ref,Path("tools/compound.py"),Path("tools/preview.py"),
           Path("crates/rufluent/components/RTheme.ruvue"),
           *[Path("tools/reference")/name for name in ("compound.jsx","compound.cjs","stable.cjs","package-lock.json")]]
report = dict(engine=engine,version=web["version"],cliSha256=digest(Path(cli)),
              sources={p.as_posix():digest(p) for p in sources},cases={},issues=[])


def edge_error(a,b):
    def edges(box):
        return (box["x"],box["y"],box["x"]+box["width"],box["y"]+box["height"])
    return max(abs(x-y) for x,y in zip(edges(a),edges(b),strict=True))


def rgb(value):
    return "#" + bytes(map(int,re.findall(r"[0-9]+",value))).hex()


for key, case in web["cases"].items():
    theme, scale = key.split("-")
    scenario = root/f"{engine}-{key}.json"
    samples = case["states"]
    rows = samples["rest"]["rows"]
    names = {r["label"]: r["label"]+" "+r["detail"] for r in rows}
    steps, checks, states, controls = [], [], {}, {}
    def capture(state):
        ref = root/f"{key}-{state}.png"
        assert samples[state]["hashes"] == [digest(ref)]*5
        steps.append({"screenshot":(root/f"{engine}-{key}-{state}.png").as_posix()})
        controls[state] = len(steps)
        steps.append({"inspect":names["Create"]})
        for row in samples[state]["rows"]:
            for prop,prefix in (("label",""),("detail","detail")):
                def css(name):
                    return row[prefix+name.title() if prefix else name]
                checks.append((len(steps),state,row[prop],dict(color=rgb(css("color")),
                    fontSize=int(css("size")[:-2]),fontWeight=int(css("weight")))))
                steps.append({"inspect":row[prop]})
    capture("rest")
    for event in case["trace"]:
        steps.extend([{"key":event["key"]},{"assertFocused":names[event["focus"]]}])
    capture("focus")
    steps.append({"hover":names["Create"]})
    capture("hover")
    steps.append({"press":names["Create"]})
    capture("press")
    steps.append({"release":names["Create"]})
    scenario.write_bytes(json.dumps(steps).encode())
    def run(action,*args):
        cmd = [cli,action,str(entry),"--backend","ruvis","--ruvis-path",renderer,
               "--theme",theme,"--scale",scale,"--engine",engine,"--json",*args]
        result = preview.run(cmd,capture_output=True,encoding="utf8",timeout=150)
        data = json.loads(result.stdout)
        if not data["ok"] or data["engine"]!=engine:
            raise RuntimeError(data["diagnostics"])
        return data
    data = run("test","--scenario",str(scenario))
    assert len(data["steps"]) == len(steps)
    events = [e["args"][0] for e in data["events"] if e["name"]=="pressed"]
    if events != case["actions"]:
        report["issues"].append([key,"actions",events])
    nodes = run("tree")["elements"]
    boxes = []
    for row in rows:
        label = row["label"]
        button, = [n for n in nodes if n["role"]=="Button" and n["label"]==names[label]]
        assert button["disabled"]==row["disabled"]
        index, = [i for i,n in enumerate(nodes) if n["text"]==row["detail"]]
        bounds = dict(box=button["layoutBounds"],secondary=nodes[index-1]["layoutBounds"])
        if row["icon"]:
            icons = [n["layoutBounds"] for n in nodes if n["layoutBounds"]["width"]==40
                     and n["layoutBounds"]["height"]==40 and bounds["box"]["y"]<=n["layoutBounds"]["y"]
                     <bounds["box"]["y"]+bounds["box"]["height"]]
            assert icons and all(icon==icons[0] for icon in icons)
            bounds["icon"] = icons[0]
        error = max(edge_error(row[k],box) for k,box in bounds.items())
        if error>1:
            report["issues"].append([key,label,"bounds",error])
        boxes.append(dict(label=label,edgeError=error,**bounds))
    for state in samples:
        native = root/f"{engine}-{key}-{state}.png"
        actual,reference = [Image.open(p).convert("RGB") for p in (native,root/f"{key}-{state}.png")]
        assert actual.size == reference.size
        delta = ImageChops.difference(actual,reference)
        pixels = sum(rgb_pixel!=(0,0,0) for rgb_pixel in zip(*(c.tobytes() for c in delta.split())))
        semantics = data["steps"][controls[state]]["semantics"]
        focus = {prop:semantics[prop] for prop in ("focused","focusVisible","pressed")}
        target = samples[state]["rows"][0]
        for flag in ("focused", "focusVisible", "fluentFocus", "active"):
            assert samples[state]["before"][flag] == target[flag], (key, state, flag)
        if focus["focusVisible"] != target["focusVisible"]:
            report["issues"].append([key,state,"css-focus-visible",focus])
        expected = {"focused": target["focused"], "pressed": samples[state]["held"]}
        for prop, value in expected.items():
            if focus[prop] != value:
                report["issues"].append([key,state,prop,focus[prop],value])
        # Preserve both raw differences until input modality and CSS active are observable.
        if focus["pressed"] != target["active"]:
            report["issues"].append([key,state,"pressed-vs-css-active",focus["pressed"],target["active"]])
        if focus["focusVisible"] != target["fluentFocus"]:
            report["issues"].append([key,state,"css-vs-fluent-focus",focus["focusVisible"],target["fluentFocus"]])
        states[state] = dict(focus=focus,held=samples[state]["held"],cssActive=target["active"],
                             fluentFocus=target["fluentFocus"],native=digest(native),
                             differentPixels=pixels,styles={},samples={})
        if pixels:
            report["issues"].append([key,state,"pixels",pixels])
        for row in rows:
            rect = row["box"]
            for name,offset in (("stroke",0),("fill",4)):
                point = (round((rect["x"]+rect["width"]/2)*int(scale)),round((rect["y"]+offset)*int(scale)))
                pair = [im.getpixel(point) for im in (actual,reference)]
                states[state]["samples"][row["label"]+"-"+name] = pair
                if pair[0]!=pair[1]:
                    report["issues"].append([key,state,row["label"],name,pair])
    for index,state,text,expected in checks:
        style = data["steps"][index]["style"]
        actual = {name:style[name] for name in expected}
        states[state]["styles"][text] = actual
        if actual!=expected:
            report["issues"].append([key,state,text,"style",actual,expected])
    # Keep the original interaction trace independent of pointer cancellation.
    actions = {
        "release": {}, "arrow": {"key":"ArrowRight"}, "repeat": {"press":names["Create"]},
        "outside": {"pointerMove":[310,630]}, "cancel": {"pointerUp":[310,630]},
        "click": {"click":names["Create"]}, "leave": {"key":"Tab"}, "return": {"key":"Shift+Tab"},
    }
    assert list(actions) == [m["stage"] for m in case["modality"]]
    extended = steps.copy()
    indices = {}
    for name, action in actions.items():
        if name == "click":
            box = rows[0]["box"]
            point = [round(box[a]+box[b]/2) for a,b in (("x","width"),("y","height"))]
            extended.extend([{op:point} for op in ("pointerMove","pointerDown","pointerUp")])
        elif action:
            extended.append(action)
        indices[name] = len(extended)
        extended += [{"inspect":names["Create"]},
                     {"screenshot":(root/f"{engine}-{key}-modality-{name}.png").as_posix()}]
    trace = root/f"{engine}-{key}-modality.json"
    trace.write_bytes(json.dumps(extended).encode())
    replay = run("test","--scenario",str(trace))
    assert len(replay["steps"]) == len(extended)
    emitted = [e["args"][0] for e in replay["events"] if e["name"]=="pressed"]
    if emitted != case["actions"] + ["Create"]:
        report["issues"].append([key,"cancel-or-reclick",emitted])
    modality = {}
    def check_strokes(stage, browser, actual):
        strokes = {}
        for row in rows:
            box = row["box"]
            x = round((box["x"] + box["width"]/2) * int(scale))
            y = round(box["y"] * int(scale))
            def sample(image):
                return [image.getpixel((x, y+i))[:3] for i in range(3*int(scale))]
            strokes[row["label"]] = pair = [sample(browser),sample(actual)]
            if pair[0] != pair[1]:
                report["issues"].append([key,stage,row["label"],"stroke-layers",pair])
        return strokes
    for name, state in states.items():
        with Image.open(root/f"{key}-{name}.png") as browser, Image.open(root/f"{engine}-{key}-{name}.png") as actual:
            state["strokes"] = check_strokes(name,browser,actual)
    for expected in case["modality"]:
        name = expected["stage"]
        sem = replay["steps"][indices[name]]["semantics"]
        for field, prop in (("focused","focused"),("css","focusVisible"),("held","pressed")):
            if sem[prop] != expected[field]:
                report["issues"].append([key,name,prop,sem[prop],expected[field]])
        file = f"{key}-modality-{name}.png"
        assert expected["hashes"] == [digest(root/file)]*5
        with Image.open(root/file) as ref_image, Image.open(root/f"{engine}-{file}") as actual_image:
            assert ref_image.size == actual_image.size
            strokes = check_strokes(name,ref_image,actual_image)
            delta = ImageChops.difference(ref_image.convert("RGB"),actual_image.convert("RGB"))
            changed = sum(any(pixel) for pixel in zip(*(c.tobytes() for c in delta.split())))
        modality[name] = dict(strokes=strokes,focused=sem["focused"],css=sem["focusVisible"],pressed=sem["pressed"],
                              held=expected["held"],fluent=expected["fluent"],differentPixels=changed)
        if changed:
            report["issues"].append([key,name,"pixels",changed])
    report["cases"][key] = dict(steps=len(steps),modalitySteps=len(extended),modality=modality,events=events,boxes=boxes,states=states)
Path(f"target/compound/compound-{engine}.json").write_bytes((json.dumps(report,indent=2)+"\n").encode())
print(engine,len(report["issues"]),[x for x in report["issues"] if "pixels" not in x][:4])
sys.exit(int(bool(report["issues"])))
