"""Compare Fluent MenuButton geometry, paint, activation and focus."""
from pathlib import Path
import json
import sys

from PIL import Image, ImageChops
from evidence import digest
import preview

cli, renderer, engine = sys.argv[1:]
root = Path("target/menu-button")
entry = Path("examples/menu-button/App.ruvue")
ref = Path("target/menu-button/menu-button-react.json")
web = json.loads(ref.read_bytes())
assert web["version"] == "9.75.0" and set(web["cases"]) == {"light-1","light-2","dark-1","dark-2"}
sources = [entry,entry.with_name("Slots.ruvue"),Path("crates/rufluent/components/button.css"),entry.with_name("Buttons.ruvue"),ref,Path("tools/menu_button.py"),Path("tools/preview.py"),
           Path("crates/rufluent/components/RTheme.ruvue"),
           *sorted(Path("crates/rufluent/components/overlay").glob("RMenu*.ruvue")),
           *[Path("tools/reference")/name for name in ("menu-button.jsx","menu-button.cjs","stable.cjs","package-lock.json")]]
report = dict(engine=engine,version=web["version"],cliSha256=digest(Path(cli)),
              sources={p.as_posix():digest(p) for p in sources},cases={},issues=[])


def edge_error(a,b):
    def edges(box):
        return (box["x"],box["y"],box["x"]+box["width"],box["y"]+box["height"])
    return max(abs(x-y) for x,y in zip(edges(a),edges(b),strict=True))


for key, case in web["cases"].items():
    theme, scale = key.split("-")
    assert len(case["rows"]) == 10 and len(case["trace"]) == 7
    assert case["hashes"] == [digest(root/f"{key}.png")]*5
    native = root/f"{engine}-{key}.png"
    scenario = native.with_suffix(".json")
    steps = [{"screenshot":native.as_posix()}]
    for state in case["trace"]:
        steps.extend([{"key":state["key"]},{"assertFocused":state["focus"]},
                      {"assertSemantics":{"label":"Actions","role":"Button","hasPopup":True,
                                          "expanded":state["expanded"]}}])
    scenario.write_bytes(json.dumps(steps).encode())
    def run(action,*flags,source=entry):
        result = preview.run([cli,action,str(source),"--backend","ruvis","--ruvis-path",renderer,
            "--theme",theme,"--scale",scale,"--engine",engine,"--json",*flags],
            capture_output=True,encoding="utf8",timeout=150)
        data = json.loads(result.stdout)
        if not data["ok"] or data["engine"] != engine:
            raise RuntimeError(data["diagnostics"])
        return data
    data = run("test","--scenario",str(scenario))
    assert len(data["steps"]) == len(steps)
    commands = [event["args"][0] for event in data["events"] if event["name"] == "command"]
    if commands != case["trace"][-1]["commands"]:
        report["issues"].append([key,"commands",commands])
    nodes = run("tree")["elements"]
    buttons = [i for i,node in enumerate(nodes) if node["role"] == "Button"]
    rows = []
    for i,expected in zip(buttons,case["rows"],strict=True):
        button = nodes[i]
        label = button["label"]
        assert label == expected["label"]
        for prop in ("expanded","disabled"):
            if button[prop] != expected[prop]:
                report["issues"].append([key,label,prop,button[prop]])
        # The arrow slot follows the caption text in the rendered tree.
        caption = next(j for j in range(i+1,len(nodes)) if nodes[j]["text"] == label)
        arrow = nodes[caption+1]["layoutBounds"]
        box = button["layoutBounds"]
        error = max(edge_error(box,expected["box"]),edge_error(arrow,expected["arrow"]))
        rows.append(dict(label=label,box=box,arrow=arrow,edgeError=error))
        if error > 1:
            report["issues"].append([key,label,"bounds",error])
    actual,reference = [Image.open(p).convert("RGB") for p in (native,root/f"{key}.png")]
    assert actual.size == reference.size
    for row in rows:
        box = row["box"]
        x,y = box["x"] + box["width"]/2, box["y"]
        for name,offset in (("border",0),("fill",4)):
            point = (round(x*int(scale)),round((y+offset)*int(scale)))
            pair = [im.getpixel(point) for im in (actual,reference)]
            row[name] = pair
            if pair[0] != pair[1]:
                report["issues"].append([key,row["label"],name,pair])
    delta = ImageChops.difference(actual,reference)
    count = sum(rgb!=(0,0,0) for rgb in zip(*(c.tobytes() for c in delta.split())))
    if count:
        report["issues"].append([key,"pixels",count])
    slots = entry.with_name("Slots.ruvue")
    expected = case["slotRows"]
    browser = root/f"{key}-slots.png"
    assert len(expected)==6 and case["slotHashes"]==[digest(browser)]*5
    sample = root/f"{engine}-{key}-slots.png"
    scenario = sample.with_suffix(".json")
    checks = [{"screenshot":sample.as_posix()}]
    for row in expected:
        checks.extend([{"key":"Tab"},{"assertFocused":row["name"]},
                       {"assertSemantics":{"label":row["name"],"role":"Button","hasPopup":True}}])
        if row["text"]:
            checks.append({"assertVisible":row["text"]})
    scenario.write_bytes(json.dumps(checks).encode())
    replay = run("test","--scenario",str(scenario),source=slots)
    assert len(replay["steps"])==len(checks) and all(step["ok"] for step in replay["steps"])
    elements = run("tree",source=slots)["elements"]
    button_indices = [i for i,n in enumerate(elements) if n["role"]=="Button"]
    slot_rows = []
    for idx, end, row in zip(button_indices,button_indices[1:]+[len(elements)],expected,strict=True):
        node = elements[idx]
        assert node["label"]==row["name"]
        error = edge_error(node["layoutBounds"],row["box"])
        if error > 1:
            report["issues"].append([key,row["name"],"slot box",error])
        sizes = [n["layoutBounds"]["width"] for n in elements[idx+1:end] if
                 n["layoutBounds"]["height"]==n["layoutBounds"]["width"]]
        flags = dict(icon=20 in sizes,arrow=12 in sizes)
        for field,value in flags.items():
            if value!=row[field]:
                report["issues"].append([key,row["name"],field,value,row[field]])
        slot_rows.append(dict(name=node["label"],edgeError=error,**flags))
    with Image.open(sample) as a, Image.open(browser) as b:
        assert a.size==b.size
        diff=ImageChops.difference(a.convert("RGB"),b.convert("RGB"))
        slot_pixels=sum(any(rgb) for rgb in zip(*(c.tobytes() for c in diff.split())))
    if slot_pixels:
        report["issues"].append([key,"slot pixels",slot_pixels])
    report["cases"][key] = dict(rows=rows,slotRows=slot_rows,slotSteps=len(checks),slotPixels=slot_pixels,steps=len(steps),commands=commands,
                                 differentPixels=count,native=digest(native))
Path(f"target/menu-button/menu-button-{engine}.json").write_bytes((json.dumps(report,indent=2)+"\n").encode())
print(engine, len(report["issues"]),report["issues"][:6])
sys.exit(int(bool(report["issues"])))
