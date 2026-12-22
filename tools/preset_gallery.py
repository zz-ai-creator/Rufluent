"""Exercise a named typography sample through the public Gallery navigation."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import os

from PIL import Image

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("cli", type=Path)
parser.add_argument("--engine", choices=["quickjs", "v8"], required=True)
parser.add_argument("--ruvis-path", type=Path, required=True)
parser.add_argument("--theme", choices=["light","dark"])
parser.add_argument("--scale", type=int, choices=[1,2])
mode = parser.add_mutually_exclusive_group()
mode.add_argument("--labels", action="store_true")
mode.add_argument("--icons", action="store_true")
mode.add_argument("--buttons", action="store_true")
mode.add_argument("--dialog", action="store_true")
mode.add_argument("--tooltip", action="store_true")
mode.add_argument("--popover", action="store_true")
mode.add_argument("--cards", action="store_true")
mode.add_argument("--breadcrumb", action="store_true")
mode.add_argument("--accordion", action="store_true")
mode.add_argument("--tabs", action="store_true")
mode.add_argument("--spin", action="store_true")
mode.add_argument("--select", action="store_true")
mode.add_argument("--switch", action="store_true")
mode.add_argument("--radio", action="store_true")
mode.add_argument("--checkbox", action="store_true")
mode.add_argument("--field", action="store_true")
mode.add_argument("--input", action="store_true")
mode.add_argument("--textarea", action="store_true")
mode.add_argument("--presence", action="store_true")
mode.add_argument("--badges", action="store_true")
mode.add_argument("--dividers", action="store_true")
mode.add_argument("--progress", action="store_true")
mode.add_argument("--toggles", action="store_true")
args = parser.parse_args()
out = Path("target/dialog-gallery" if args.dialog else "target/tooltip-gallery" if args.tooltip else "target/popover-gallery" if args.popover else "target/card-gallery" if args.cards else "target/breadcrumb-gallery" if args.breadcrumb else "target/accordion-gallery" if args.accordion else "target/tab-gallery" if args.tabs else "target/spin-gallery" if args.spin else "target/select-gallery" if args.select else "target/switch-gallery" if args.switch else "target/radio-gallery" if args.radio else "target/checkbox-gallery" if args.checkbox else "target/field-gallery" if args.field else "target/input-gallery" if args.input else "target/textarea-gallery" if args.textarea else "target/presence-gallery" if args.presence else "target/toggle-gallery" if args.toggles else "target/progress-gallery" if args.progress else "target/divider-gallery" if args.dividers else "target/badge-gallery" if args.badges else "target/button-gallery" if args.buttons else "target/icon-gallery" if args.icons else "target/label-gallery" if args.labels else "target/preset-gallery").resolve()
out.mkdir(parents=True, exist_ok=True)
if bool(args.theme) != bool(args.scale):
    parser.error("Specify both theme and scale or omit both to run the full matrix")
catalog = json.loads(Path("catalog/themes.json").read_bytes())
binary = None
cases = [(args.theme,args.scale)] if args.theme else [(t,s) for t in ("light","dark") for s in (1,2)]
for theme, scale in cases:
    key = f"{args.engine}-{theme}-{scale}"
    png = out / f"{key}.png"
    scenario = out / f"{key}-steps.json"
    steps = [{"click":"Typography"}]
    tokens = catalog["themes"]["web"+theme.title()+"Theme"]
    for token, spec in catalog["typography"].items():
        label = token[0].upper()+token[1:]
        size = int(tokens[spec["fontSize"][6:-1]].removesuffix("px"))
        weight = int(tokens[spec["fontWeight"][6:-1]])
        steps.extend([{"assertVisible":label},
                      {"assertStyle":{"label":label,"fontSize":size,"fontWeight":weight,
                                      "color":tokens["colorNeutralForeground1"]}}])
    steps.extend([{"assertVisible":"Medium text"},
                  {"assertStyle":{"label":"Medium text","fontSize":14,"fontWeight":500,
                                  "color":tokens["colorNeutralForeground1"]}},
                  {"screenshot":png.as_posix()}, {"click":"Arabic"}, {"assertVisible":"Body1"},
                  {"assertVisible":"مرحبا بالعالم"}, {"click":"English"},
                  {"click":"Buttons"}, {"assertVisible":"Primary"}])
    if args.labels:
        steps = [
            {"click":"Options"}, {"inspect":"Shared selection"},
            {"assertSemantics":{"label":"Checked","checked":True}},
            {"click":"Shared selection"},
            {"assertSemantics":{"label":"Checked","focused":True,"checked":False}},
            {"assertSemantics":{"label":"Enabled","checked":False}},
            {"key":"Space"}, {"assertSemantics":{"label":"Checked","checked":True}},
            {"click":"Disable examples"}, {"assertSemantics":{"label":"Checked","disabled":True}},
            {"screenshot":png.as_posix()}, {"click":"Disable examples"},
            {"click":"Buttons"}, {"click":"Options"}, {"click":"Shared selection"},
            {"assertSemantics":{"label":"Checked","focused":True,"checked":False}},
        ]
    if args.icons:
        steps = [{"click":"Status"}, {"inspect":"Expand"}, {"assertVisible":"Chevron down"},
                 {"screenshot":png.as_posix()}, {"click":"Advance"}, {"click":"Buttons"},
                 {"click":"Status"}, {"inspect":"Expand"},
                 {"inspect":"Cover sample"}, {"inspect":"Contain sample"},
                 {"click":"Change image"}, {"screenshot":(out/f"{key}-changed.png").as_posix()},
                 {"click":"Change image"}, {"screenshot":(out/f"{key}-restored.png").as_posix()},
                 {"inspect":"Ada Lovelace"}, {"inspect":"Alex Morgan available active"}, {"inspect":"Guest"}]
    if args.buttons:
        steps = [{"click":"Buttons"}, {"click":"Transparent"}, {"assertVisible":"Actions invoked: 1"},
                 {"key":"Tab"}, {"assertFocused":"Pending"}, {"assertDisabled":"Pending"},
                 {"key":"Enter"}, {"key":"Space"}, {"assertVisible":"Actions invoked: 1"},
                 {"key":"Tab"}, {"assertFocused":"Expand options"}, {"inspect":"Expand options"},
                 {"screenshot":png.as_posix()}, {"key":"Space"}, {"assertVisible":"Actions invoked: 2"},
                 {"click":"Disable examples"}, {"assertDisabled":"Expand options"},
                 {"click":"Disable examples"}, {"click":"Expand options"}, {"assertVisible":"Actions invoked: 3"},
                 {"click":"Create Blank document"}, {"assertVisible":"Actions invoked: 4"},
                 {"key":"Tab"}, {"assertFocused":"Import From disk"}, {"key":"Space"},
                 {"assertVisible":"Actions invoked: 5"}, {"click":"Disable examples"},
                 {"assertDisabled":"Create Blank document"}, {"assertDisabled":"Import From disk"},
                 {"assertDisabled":"Run"}, {"assertDisabled":"Run options"}, {"click":"Disable examples"},
                 {"click":"Run"}, {"assertVisible":"Actions invoked: 6"}, {"key":"Tab"},
                 {"assertFocused":"Run options"}, {"key":"Enter"}, {"assertFocused":"Run once"},
                 {"assertSemantics":{"label":"Run options","role":"Button","expanded":True,"hasPopup":True}},
                 {"key":"ArrowDown"}, {"assertFocused":"Repeat"}, {"key":"Enter"},
                 {"assertVisible":"Actions invoked: 7"}, {"assertFocused":"Run options"},
                 {"key":"Space"}, {"assertFocused":"Run once"}, {"key":"Escape"},
                 {"assertFocused":"Run options"},
                 {"assertSemantics":{"label":"Run options","role":"Button","expanded":False,"hasPopup":True}},
                 {"assertVisible":"Actions invoked: 7"},
                 {"click":"More actions"}, {"assertFocused":"Copy"},
                 {"assertSemantics":{"label":"More actions","role":"Button","expanded":True,"hasPopup":True}},
                 {"key":"ArrowDown"}, {"assertFocused":"Save"}, {"key":"Enter"},
                 {"assertVisible":"Actions invoked: 8"}, {"assertFocused":"More actions"},
                 {"key":"Space"}, {"assertFocused":"Copy"}, {"key":"Escape"},
                 {"assertFocused":"More actions"},
                 {"assertSemantics":{"label":"More actions","role":"Button","expanded":False,"hasPopup":True}},
                 {"click":"Disable examples"}, {"assertDisabled":"More actions"},
                 {"assertVisible":"Actions invoked: 8"}]
    if args.field:
        target = {"label":"Alias", "role":"TextInput"}
        steps = [{"click":"Fields"}, {"inspect":target}, {"inspect":{"label":"Enter an alias","role":"Alert"}},
                 {"click":"Notes"}, {"key":"Tab"}, {"assertFocused":target}, {"type":"A"},
                 {"inspect":target}, {"assertVisible":"Alias accepted"}, {"screenshot":png.as_posix()},
                 {"key":"Backspace"}, {"inspect":target}, {"assertVisible":"Enter an alias"},
                 {"key":"Shift+Tab"}, {"assertFocused":"Notes"}]
    if args.input:
        steps = [{"click":"Search components"}, {"type":"input"}, {"click":"Fields"},
                 {"click":"Name"}, {"assertFocused":"Name"}, {"key":"Control+a"},
                 {"type":"A"}, {"type":"B"}, {"key":"Enter"}, {"inspect":"Name"},
                 {"screenshot":png.as_posix()}, {"key":"Control+z"}, {"inspect":"Name"},
                 {"key":"Control+y"}, {"inspect":"Name"}, {"key":"Tab"}, {"assertFocused":"Mode"},
                 {"click":"Disable examples"}, {"inspect":"Name"}]
    if args.textarea:
        steps = [{"click":"Fields"}, {"click":"Notes"}, {"assertFocused":"Notes"},
                 {"type":"A"}, {"key":"Enter"}, {"type":"B"}, {"inspect":"Notes"},
                 {"screenshot":png.as_posix()}, {"click":"Buttons"}, {"click":"Fields"},
                 {"inspect":"Notes"}, {"click":"Disable examples"}, {"click":"Fields"},
                 {"inspect":"Notes"}]
    if args.presence:
        names = ("available","away","busy")
        steps = [{"click":"Status"}, *({"inspect":name} for name in names),
                 {"screenshot":png.as_posix()}, {"click":"Change image"}, {"key":"Tab"},
                 {"assertFocused":"Advance"}, {"key":"Shift+Tab"}, {"assertFocused":"Change image"},
                 {"click":"Buttons"}, {"click":"Status"},
                 *({"assertSemantics":{"label":name,"role":"Image"}} for name in names)]
    if args.badges:
        steps = [{"click":"Status"}, *({"inspect":s} for s in ("New","Ready","Failed","Attention")),
                 {"screenshot":png.as_posix()}, {"click":"Change image"}, {"key":"Tab"},
                 {"assertFocused":"Advance"}, {"key":"Shift+Tab"}, {"assertFocused":"Change image"},
                 {"click":"Buttons"}, {"click":"Status"}, {"assertVisible":"Ready"},
                 {"assertVisible":"0"}, {"click":"Advance"}, {"assertVisible":"1"},
                 *[{"click":"Advance"} for _ in range(8)], {"assertVisible":"9"},
                 {"click":"Advance"}, {"assertVisible":"9+"}, {"inspect":"9+"},
                 {"screenshot":(out/f"{key}-overflow.png").as_posix()}]
    if args.dividers:
        steps = [{"click":"Status"}, {"assertVisible":"Presence"},
                 {"assertSemantics":{"label":"Presence","role":"Separator","orientation":"horizontal"}},
                 {"screenshot":png.as_posix()}, {"click":"Change image"}, {"key":"Tab"},
                 {"assertFocused":"Advance"}, {"key":"Shift+Tab"}, {"assertFocused":"Change image"},
                 {"click":"Buttons"}, {"click":"Status"}, {"assertVisible":"Presence"}]
    if args.progress:
        steps = [{"click":"Status"}, {"click":"Change image"}, {"key":"Tab"}, {"assertFocused":"Advance"}]
        steps.extend([{"inspect":"In progress"}, {"advanceMs":750},
                      {"screenshot":(out/f"{key}-pending.png").as_posix()}])
        for count in range(12):
            if count:
                steps.extend([{"key":"Space"}, {"advanceMs":300}])
            steps.append({"assertSemantics":{"label":"Completion","role":"ProgressBar",
                                            "valueMin":0,"valueMax":10,"valueNow":count % 11}})
            if count == 5:
                steps.append({"screenshot":png.as_posix()})
        steps.extend([{"key":"Shift+Tab"}, {"assertFocused":"Change image"}])
        steps.extend([{"click":"Buttons"}, {"click":"Status"}, {"inspect":"In progress"}])
    if args.dialog:
        surface = {"label":"Save changes?","role":"Dialog"}
        title = {"label":"Save changes?","role":"Heading"}
        steps = [{"click":"Dialog"}, {"assertHidden":surface}, {"click":"Open dialog"},
                 {"inspect":surface}, {"inspect":title}, {"assertFocused":"Cancel"},
                 {"screenshot":png.as_posix()}, {"key":"Tab"}, {"assertFocused":"Save"},
                 {"key":"Tab"}, {"assertFocused":"Cancel"}, {"key":"Shift+Tab"},
                 {"assertFocused":"Save"}, {"key":"Escape"}, {"assertHidden":surface},
                 {"assertFocused":"Open dialog"}, {"key":"Enter"}, {"assertFocused":"Cancel"},
                 {"key":"Enter"}, {"assertFocused":"Open dialog"}, {"key":"Tab"},
                 {"assertFocused":"After dialog"}, {"click":"Open dialog"},
                 {"pointerDown":[8,8]}, {"pointerUp":[8,8]}, {"assertFocused":None},
                 {"assertHidden":surface}, {"click":"Buttons"}, {"click":"Dialog"},
                 {"assertHidden":surface}]
    if args.tooltip:
        save = {"label":"Save file","role":"Button"}
        copy = {"label":"Copy link","role":"Button"}
        steps = [{"click":"Tooltip"}, {"click":"Before hints"},
                 {"assertSemantics":{**save,"description":"Save changes"}},
                 {"assertHidden":"Save changes"}, {"key":"Tab"}, {"assertFocused":save},
                 {"advanceMs":249}, {"assertHidden":"Save changes"}, {"advanceMs":1},
                 {"inspect":{"label":"Save changes","role":"Tooltip"}}, {"assertFocused":save},
                 {"screenshot":png.as_posix()}, {"key":"Tab"}, {"advanceMs":32},
                 {"assertFocused":copy}, {"assertHidden":"Save changes"},
                 {"inspect":{"label":"Copy link","role":"Tooltip"}}, {"key":"Escape"},
                 {"advanceMs":300}, {"assertHidden":{"label":"Copy link","role":"Tooltip"}},
                 {"assertVisible":copy}, {"assertFocused":copy}, {"key":"Tab"},
                 {"assertFocused":"After hints"}, {"click":"Buttons"}, {"click":"Tooltip"},
                 {"assertSemantics":{**save,"description":"Save changes"}}]
    if args.popover:
        def expanded(value):
            return {"assertSemantics":{"label":"Show details","role":"Button","expanded":value}}
        steps = [{"click":"Popover"}, expanded(False), {"assertHidden":"Review now"},
                 {"click":"Show details"}, expanded(True), {"assertFocused":"Review now"},
                 {"assertVisible":"Review the report"}, {"screenshot":png.as_posix()},
                 {"key":"Escape"}, expanded(False), {"assertFocused":"Show details"},
                 {"key":"Enter"}, expanded(True), {"assertFocused":"Review now"},
                 {"key":"Space"}, expanded(True), {"inspect":"Next report"}]
        outside_steps = [
                 {"assertFocused":"Next report"}, expanded(False), {"assertHidden":"Review now"},
                 {"key":"Shift+Tab"}, {"assertFocused":"Show details"}]
    if args.cards:
        steps = [{"click":"Cards"}, {"assertVisible":"Quarterly report"}, {"assertVisible":"Updated today"},
                 {"assertVisible":"Q4"}, {"click":"Open report"}, {"assertVisible":"Actions invoked: 1"},
                 {"key":"Tab"}, {"assertFocused":"Save report"}, {"key":"Space"},
                 {"assertVisible":"Actions invoked: 2"}, {"key":"Tab"}, {"assertFocused":"Share report"},
                 {"key":"Enter"}, {"assertVisible":"Actions invoked: 3"},
                 {"key":"Shift+Tab"}, {"assertFocused":"Save report"}, {"screenshot":png.as_posix()},
                 {"click":"Buttons"}, {"click":"Cards"}, {"assertVisible":"Actions invoked: 3"},
                 {"click":"Share report"}, {"key":"Tab"}, {"assertFocused":"Keep offline"},
                 {"assertSemantics":{"label":"Keep offline","role":"Checkbox","checked":False}},
                 {"key":"Space"}, {"assertSemantics":{"label":"Keep offline","checked":True}},
                 {"key":"Tab"}, {"assertFocused":"View details"}, {"key":"Enter"},
                 {"assertVisible":"Actions invoked: 5"}, {"assertSemantics":{"label":"Keep offline","checked":True}},
                 {"key":"Shift+Tab"}, {"assertFocused":"Keep offline"}, {"key":"Enter"},
                 {"assertSemantics":{"label":"Keep offline","checked":False}}]
    if args.breadcrumb:
        steps = [{"click":"Breadcrumb"}, {"assertVisible":"No navigation"},
                 {"assertSemantics":{"label":"Location","role":"Navigation"}},
                 {"click":"Library"}, {"assertVisible":"Visited Library"},
                 {"key":"Tab"}, {"assertFocused":"Folder"}, {"key":"Enter"},
                 {"assertVisible":"Visited Folder"}, {"key":"Tab"},
                 {"assertSemantics":{"label":"Article","role":"Button","current":"page","disabled":True,"focused":True}},
                 {"key":"Space"}, {"assertVisible":"Visited Folder"},
                 {"key":"Shift+Tab"}, {"assertFocused":"Folder"}, {"screenshot":png.as_posix()},
                 {"click":"Buttons"}, {"click":"Breadcrumb"}, {"assertVisible":"Visited Folder"}]
    if args.accordion:
        def header(label, expanded, panel):
            return {"assertSemantics":dict(label=label,role="Button",expanded=expanded,controls=panel+"-panel")}
        steps = [{"click":"Accordion"}, header("Profile",True,"profile"), header("Security",False,"security"),
                 {"assertVisible":"Profile details"}, {"assertHidden":"Security details"},
                 {"click":"Security"}, {"advanceMs":200}, header("Security",True,"security"),
                 {"assertHidden":"Profile details"}, {"assertVisible":"Security details"},
                 {"key":"Space"}, {"advanceMs":200}, header("Security",False,"security"),
                 {"key":"Enter"}, {"advanceMs":200}, {"assertVisible":"Security details"},
                 {"key":"Tab"}, {"assertFocused":"Restricted"}, {"key":"Space"}, {"advanceMs":200},
                 header("Restricted",False,"fixed"), {"assertHidden":"Restricted details"},
                 {"screenshot":png.as_posix()}, {"click":"Buttons"}, {"click":"Accordion"},
                 header("Security",True,"security")]
    if args.tabs:
        def tab(label, selected, **state):
            return {"assertSemantics":dict(label=label,role="Tab",selected=selected,**state)}
        steps = [{"assertSemantics":{"label":"Theme","role":"TabList","orientation":"horizontal"}},
                 tab("System",True), {"click":"Light"}, tab("Light",True),
                 {"key":"ArrowRight"}, tab("Dark",False,focused=True), tab("Light",True),
                 {"key":"Enter"}, tab("Dark",True), {"key":"Home"}, tab("System",False,focused=True),
                 {"key":"Space"}, tab("System",True), {"click":"Typography"},
                 {"assertSemantics":{"label":"Sample language","role":"TabList","orientation":"horizontal"}},
                 tab("English",True), {"click":"Chinese"}, tab("Chinese",True),
                 {"key":"End"}, tab("Arabic",False,focused=True), {"screenshot":png.as_posix()},
                 {"key":"Enter"}, tab("Arabic",True), tab("System",True),
                 {"click":"Buttons"}, {"click":"Typography"}, tab("Arabic",True)]
    if args.spin:
        def amount(value, **state):
            return {"assertSemantics":dict(label="Amount",role="SpinButton",value=str(value),
                                           valueNow=value,valueMin=0,valueMax=5,**state)}
        steps = [{"click":"Fields"}, amount(2), {"click":"Amount"}, {"key":"ArrowUp"},
                 amount(2.25,focused=True), {"screenshot":png.as_posix()},
                 {"key":"End"}, amount(5), {"key":"ArrowUp"}, amount(5),
                 {"key":"Home"}, amount(0), {"key":"ArrowDown"}, amount(0),
                 {"key":"Control+a"}, {"type":"3.75"}, {"key":"Enter"}, amount(3.75),
                 {"click":"Disable examples"}, amount(3.75,disabled=True),
                 {"click":"Disable examples"}, {"click":"Buttons"}, {"click":"Fields"},
                 amount(3.75,disabled=False)]
    if args.select:
        def selected(value, expanded=False, **state):
            return {"assertSemantics":dict(label="Mode",role="Select",value=value,expanded=expanded,**state)}
        steps = [{"click":"Fields"}, selected("Auto"), {"click":"Name"}, {"key":"Tab"},
                 selected("Auto",focused=True), {"key":"Space"}, selected("Auto",True),
                 {"assertVisible":"Automatic"}, {"assertVisible":"Manual"},
                 {"screenshot":png.as_posix()}, {"key":"ArrowDown"}, {"key":"Escape"},
                 selected("Manual",focused=True), {"key":"Home"}, selected("Auto"),
                 {"click":"Mode"}, {"click":"Manual"}, selected("Manual"),
                 {"click":"Disable examples"}, selected("Manual",disabled=True),
                 {"click":"Disable examples"}, {"click":"Buttons"}, {"click":"Fields"},
                 selected("Manual",disabled=False)]
    if args.switch:
        def enabled(checked, **state):
            return {"assertSemantics":dict(label="Enabled",role="Switch",checked=checked,**state)}
        steps = [{"click":"Options"},enabled(True),{"click":"Checked"},{"key":"Tab"},
                 enabled(False,focused=True),{"key":"Enter"},enabled(False),
                 {"keyDown":"Space"},enabled(False),{"keyUp":"Space"},enabled(True),{"advanceMs":200},
                 {"screenshot":png.as_posix()},
                 {"assertSemantics":{"label":"Checked","role":"Checkbox","checked":True}},
                 {"click":"Disable examples"},enabled(True,disabled=True),
                 {"click":"Disable examples"},{"click":"Enabled"},enabled(False),
                 {"click":"Buttons"},{"click":"Options"},enabled(False,disabled=False)]
    if args.radio:
        def radio(label, checked, **state):
            return {"assertSemantics":dict(label=label, role="Radio", checked=checked, **state)}
        steps = [{"click":"Options"},
                 {"assertSemantics":{"label":"Density","role":"RadioGroup","orientation":"horizontal"}},
                 radio("Compact",True),radio("Standard",False,disabled=True),radio("Spacious",False),
                 {"click":"Pinned"},{"key":"Tab"},{"assertFocused":"Compact"},
                 {"key":"ArrowRight"},radio("Spacious",True,focused=True),radio("Compact",False),
                 {"screenshot":png.as_posix()},{"key":"ArrowRight"},radio("Compact",True,focused=True),
                 {"key":"ArrowLeft"},radio("Spacious",True,focused=True),
                 {"click":"Disable examples"},radio("Spacious",True,disabled=True),radio("Compact",False,disabled=True),
                 {"click":"Disable examples"},{"click":"Buttons"},{"click":"Options"},
                 radio("Spacious",True,disabled=False),{"click":"Compact"},radio("Compact",True)]
    if args.checkbox:
        def choice(checked, **state):
            return {"assertSemantics":dict(label="Checked", role="Checkbox", checked=checked, **state)}
        steps = [{"click":"Options"}, choice(True), {"click":"Shared selection"},
                 choice(False,focused=True), {"key":"Enter"}, choice(False),
                 {"keyDown":"Space"}, choice(False), {"keyUp":"Space"}, choice(True),
                 {"key":"Tab"}, {"assertFocused":"Enabled"}, {"key":"Shift+Tab"},
                 {"assertFocused":"Checked"}, {"screenshot":png.as_posix()},
                 {"click":"Checked"}, choice(False), {"click":"Disable examples"},
                 choice(False,disabled=True), {"click":"Disable examples"}, choice(False,disabled=False),
                 {"click":"Buttons"}, {"click":"Options"}, choice(False)]
    if args.toggles:
        def pinned(value, **state):
            return {"assertSemantics":dict(label="Pinned",role="Button",ariaPressed=value,**state)}
        steps = [{"click":"Options"}, pinned(True), {"click":"Pinned"}, pinned(False),
                 {"assertSemantics":{"label":"Checked","checked":False}},
                 {"keyDown":"Space"}, pinned(False,pressed=True), {"keyUp":"Space"}, pinned(True,pressed=False),
                 {"screenshot":png.as_posix()}, {"key":"Enter"}, pinned(False),
                 {"click":"Checked"}, pinned(True), {"click":"Disable examples"}, pinned(True,disabled=True),
                 {"click":"Disable examples"}, {"click":"Buttons"}, {"click":"Options"}, pinned(True,disabled=False)]
    scenario.write_bytes(json.dumps(steps).encode())
    if binary is None:
        result = subprocess.run([args.cli, "test", "-p", "rufluent-gallery", "--engine", args.engine,
                                 "--scenario", scenario, "--ruvis-path", args.ruvis_path,
                                 "--theme", theme, "--scale", str(scale), "--json"],
                                capture_output=True, timeout=270,
                                env=dict(os.environ, RUVUE_DEV_HOST="off",
                                         RUVUE_OUTPUT_DIR=str(out / "compiled")))
        if not result.stdout.strip():
            raise RuntimeError((key, result.returncode, result.stderr.decode("utf8", "replace")[-2000:]))
        data = json.loads(result.stdout)
        if not data["ok"] or data["execution"] != "compiled" or data["engine"] != args.engine:
            raise ValueError(data["diagnostics"][:3])
        binary = Path(data["executable"]).resolve(strict=True)
        if not binary.is_relative_to(Path("target").resolve()):
            raise ValueError(binary)
        digest = hashlib.sha256(binary.read_bytes()).hexdigest()
    else:
        if digest != hashlib.sha256(binary.read_bytes()).hexdigest():
            raise ValueError("Gallery binary changed")
        opts = dict(command="test", theme=theme, scale=scale, scenario=scenario.as_posix())
        result = subprocess.run([binary, json.dumps(opts)], capture_output=True, timeout=60)
        if not result.stdout.strip():
            raise RuntimeError((key, result.returncode, result.stderr.decode("utf8", "replace")[-2000:]))
        data = json.loads(result.stdout)
        data.setdefault("engine",args.engine)
        data.setdefault("diagnostics",[])
        data.setdefault("ok",result.returncode == 0 and not data["diagnostics"])
    if args.popover:
        # Named activation bypasses pointer dismissal. Locate the outside target before replay.
        if not data["ok"] or not all(step["ok"] for step in data["steps"]):
            raise RuntimeError(data["diagnostics"])
        box = data["steps"][-1]["layoutBounds"]
        point = [round(box[axis]+box[size]/2) for axis,size in (("x","width"),("y","height"))]
        steps += [{"pointerDown":point},{"pointerUp":point}] + outside_steps
        scenario.write_bytes(json.dumps(steps).encode())
        opts = dict(command="test", theme=theme, scale=scale, scenario=scenario.as_posix())
        result = subprocess.run([binary, json.dumps(opts)], capture_output=True, timeout=60)
        data = json.loads(result.stdout)
        data.setdefault("engine",args.engine)
        data.setdefault("diagnostics",[])
        data.setdefault("ok",result.returncode == 0 and not data["diagnostics"])
        data["executable"] = str(binary)
    if [s["action"] for s in data["steps"]] != [next(iter(s)) for s in steps]:
        raise ValueError("Incomplete Gallery scenario")
    data["binarySha256"] = digest
    (out / f"{key}.json").write_bytes(json.dumps(data).encode())
    if (result.returncode or not data["ok"] or data["diagnostics"] or data["engine"] != args.engine
            or len(data["steps"]) != len(steps) or not all(s["ok"] for s in data["steps"])):
        raise RuntimeError(data["diagnostics"][:3])
    if args.dialog:
        modal, heading = [data["steps"][i]["semantics"] for i in (3,4)]
        if not (modal["ariaModal"] and heading["level"] == 2 and heading["elementId"]
                and modal["labelledBy"] == heading["elementId"]):
            raise ValueError((key, modal, heading))
    if args.field:
        live = json.loads(Path("target/field-web/reference.json").read_bytes())["live"]
        for index, expected in zip((1, 7, 11), live, strict=True):
            state = data["steps"][index]["semantics"]
            for prop in ("focused", "invalid", "required", "value", "description"):
                if state[prop] != expected[prop]:
                    raise ValueError((key, index, prop, expected[prop], state[prop]))
            error = index != 7
            description = ("Enter an alias" if error else "Alias accepted") + " Short name"
            if (not state["required"] or state["invalid"] != error or state["description"] != description
                    or state["value"] != ("" if error else "A") or state["accessibilityHidden"]):
                raise ValueError(state)
    if args.input:
        for index, expected in ((9, "AB"), (12, "Alex"), (14, "AB"), (18, "AB")):
            item = data["steps"][index]["semantics"]
            if (item["role"] != "TextInput" or item["multiline"] or item["value"] != expected
                    or item["disabled"] != (index == 18) or item["accessibilityHidden"]):
                raise ValueError(item)
    if args.textarea:
        for index in (6, 10, 13):
            item = data["steps"][index]["semantics"]
            if (item["role"] != "TextInput" or not item["multiline"] or item["value"] != "A\nB"
                    or item["disabled"] != (index == 13) or item["accessibilityHidden"]):
                raise ValueError(item)
    if args.labels:
        label = data["steps"][1]["semantics"]
        if label["role"] != "Label" or label["labelFor"] != "shared-choice":
            raise ValueError(label)
    if args.icons:
        for index in (14,15,16):
            item = data["steps"][index]
            if (item["semantics"]["role"]!="Image" or item["semantics"]["accessibilityHidden"] or
                    item["bounds"]["width"] != 40 or item["bounds"]["height"] != 40):
                raise ValueError(item)
        for index in (8,9,14):
            item = data["steps"][index]
            box = item["bounds"]
            size = 40 if index == 14 else 48
            if item["semantics"]["role"] != "Image" or box["width"] != size or box["height"] != size:
                raise ValueError(item)
            rect = tuple(int(v*scale) for v in (box["x"],box["y"],box["x"]+size,box["y"]+size))
            initial,changed,restored = [Image.open(out/f"{key}{suffix}.png").convert("RGB").crop(rect).tobytes()
                                         for suffix in ("","-changed","-restored")]
            if initial == changed or initial != restored:
                raise ValueError((key,index,"image replacement"))
        for index in (1,7):
            item = data["steps"][index]
            if (item["semantics"]["role"] != "Image" or item["semantics"]["accessibilityHidden"]
                    or item["bounds"]["width"] != 20 or item["bounds"]["height"] != 20):
                raise ValueError(item)
    if args.presence:
        for index,name in enumerate(names,1):
            item = data["steps"][index]
            sem = item["semantics"]
            if (sem["role"] != "Image" or sem["name"] != name or sem["accessibilityHidden"]
                    or sem["focused"] or any(item["bounds"][k]!=16 for k in ("width","height"))):
                raise ValueError(item)
    if args.badges:
        overflow = data["steps"][-2]
        if overflow["text"] != "9+" or overflow["semantics"]["focused"] or overflow["semantics"]["accessibilityHidden"]:
            raise ValueError(overflow)
        for index, label in enumerate(("New","Ready","Failed","Attention"), 1):
            item = data["steps"][index]["semantics"]
            # Badge renders plain text. The CLI reports its value on the leaf, with no widget role.
            if (data["steps"][index]["text"] != label or data["steps"][index]["label"] != label
                    or item["role"] is not None or item["name"] is not None
                    or item["accessibilityHidden"] or item["focused"]):
                raise ValueError(item)
    if args.progress:
        for index in (4,-1):
            state = data["steps"][index]["semantics"]
            if (state["role"]!="ProgressBar" or state.get("valueNow") is not None
                    or state["accessibilityHidden"] or state["focused"]):
                raise ValueError(state)
    if args.buttons:
        item = data["steps"][11]
        if item["semantics"]["role"] != "Button" or any(item["bounds"][k]!=32 for k in ("width","height")):
            raise ValueError(item)
    with Image.open(png) as image:
        if image.size != (960 * scale, 640 * scale):
            raise ValueError(image.size)
    print(key, len(steps), hashlib.sha256(png.read_bytes()).hexdigest(), flush=True)
