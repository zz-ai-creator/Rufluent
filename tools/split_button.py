"""Compare Fluent SplitButton geometry, paint, activation and focus."""
from pathlib import Path
import json
import sys

from PIL import Image, ImageChops
from evidence import digest
import preview

cli, renderer, engine = sys.argv[1:]
root = Path("target/split-button")
entry = Path("examples/split-button/App.ruvue")
ref = Path("target/split-button/split-button-react.json")
web = json.loads(ref.read_bytes())
assert web["version"] == "9.75.0" and set(web["cases"]) == {"light-1","light-2","dark-1","dark-2"}
sources = [entry,Path("crates/rufluent/components/button.css"),entry.with_name("Buttons.ruvue"),ref,Path("tools/split_button.py"),Path("tools/preview.py"),
           Path("crates/rufluent/components/RTheme.ruvue"),Path("crates/rufluent/components/overlay/RSplitButton.ruvue"),
           *sorted(Path("crates/rufluent/components/overlay").glob("RMenu*.ruvue")),
           *[Path("tools/reference")/name for name in ("split-button.jsx","split-button.cjs","stable.cjs","package-lock.json")]]
report = dict(engine=engine,version=web["version"],cliSha256=digest(Path(cli)),
              sources={p.as_posix():digest(p) for p in sources},cases={},issues=[])


def edge_error(a,b):
    def edges(box):
        return (box["x"],box["y"],box["x"]+box["width"],box["y"]+box["height"])
    return max(abs(x-y) for x,y in zip(edges(a),edges(b),strict=True))


for key, case in web["cases"].items():
    theme, scale = key.split("-")
    assert len(case["rows"]) == 20 and len(case["trace"]) == 9
    assert case["hashes"] == [digest(root/f"{key}.png")]*5
    native = root/f"{engine}-{key}.png"
    scenario = native.with_suffix(".json")
    steps = [{"screenshot":native.as_posix()}]
    for state in case["trace"]:
        steps.extend([{"key":state["key"]},{"assertFocused":state["focus"]},
                      {"assertSemantics":{"label":"More","role":"Button","hasPopup":True,
                                          "expanded":state["expanded"]}}])
    scenario.write_bytes(json.dumps(steps).encode())
    def run(action,*flags):
        result = preview.run([cli,action,str(entry),"--backend","ruvis","--ruvis-path",renderer,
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
        for prop in (("expanded","disabled") if expected["arrow"] else ("disabled",)):
            if button[prop] != expected[prop]:
                report["issues"].append([key,label,prop,button[prop]])
        box = button["layoutBounds"]
        error = edge_error(box,expected["box"])
        arrow = None
        if expected["arrow"]:
            arrow = nodes[i+1]["layoutBounds"]
            error = max(error,edge_error(arrow,expected["arrow"]))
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
        if row["arrow"] is None:
            point = (round((box["x"]+box["width"])*int(scale))-1,round((y+box["height"]/2)*int(scale)))
            pair = [im.getpixel(point) for im in (actual,reference)]
            row["separator"] = pair
            if pair[0] != pair[1]:
                report["issues"].append([key,row["label"],"separator",pair])
    delta = ImageChops.difference(actual,reference)
    count = sum(rgb!=(0,0,0) for rgb in zip(*(c.tobytes() for c in delta.split())))
    if count:
        report["issues"].append([key,"pixels",count])
    report["cases"][key] = dict(rows=rows,steps=len(steps),commands=commands,
                                 differentPixels=count,native=digest(native))
Path(f"target/split-button/split-button-{engine}.json").write_bytes((json.dumps(report,indent=2)+"\n").encode())
print(engine, len(report["issues"]),report["issues"][:6])
sys.exit(int(bool(report["issues"])))
