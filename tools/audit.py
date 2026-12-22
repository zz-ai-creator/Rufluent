"""Check pilot evidence integrity separately from the full parity decision."""
import json
from pathlib import Path
import sys

from check_pilot import regressions
import card_contract
from checkbox_samples import classify as checkbox_samples
from performance_checks import issues as performance_issues
from evidence import digest
from lifetime import dynamic_issues
from keyboard import matches, scenarios

catalog = Path("catalog")
failures = []
open_cases = []
reports = {}


def read(name):
    if name.startswith("popover-"):
        source = Path("target/popover") / (name.removeprefix("popover-") + ".json")
        return json.loads(source.read_text(encoding="utf8"))
    source = catalog / (name + ".json")
    for suite in ("performance", "typography", "text"):
        measured = Path("target") / suite / source.name
        if name.startswith(suite + "-") and measured.is_file():
            source = measured
    return json.loads(source.read_text(encoding="utf8"))


def verify_files(name, files):
    for source, expected in files.items():
        path = Path(source)
        if not path.is_file() or digest(path) != expected:
            failures.append(f"{name}: missing or stale {source}")


for name in ("pilot", "pilot-2x"):
    report = read(name)
    failures.extend(f"{name}: {msg}" for msg in regressions(report))
    verify_files(name,report["analysis"])
    if (report["scale"] != (1 if name=="pilot" else 2) or report["reference"]!="9.75.0"
            or report["gate"]["solidColorTolerance"]!=0 or report["gate"]["edgeTolerance"]!=1
            or report["gate"]["issues"]):
        failures.append(name+": inconsistent pilot gate")
    for theme, group in report["themes"].items():
        if set(group["frames"]) != set(group["states"]) | {"changed"} or any(
                len(h)!=5 or len(set(h))!=1 for h in group["frames"].values()):
            failures.append(f"{name} {theme}: missing or unstable browser frames")
        regions = group["regions"]
        if regions["button-focus"]["focusWidth"] != [[2,2]]*4:
            open_cases.append(f"{name} {theme}: focus dimensions")
        a,b = regions["input-focus"]["selectionBackground"]
        if a!=b:
            open_cases.append(f"{name} {theme}: input selection")
        for state in ("select-focus","select-press"):
            if regions[state]["straightEdgeMismatch"]:
                open_cases.append(f"{name} {theme} {state}: border or focus line")
        for state,region in regions.items():
            if region["counts"].get("outside"):
                open_cases.append(f"{name} {theme} {state}: unclassified outside pixel")
            if sum(region["counts"].values())!=region["changed"]:
                failures.append(f"{name} {theme} {state}: incomplete pixel counts")
        for tag, box in group["boxes"].items():
            expected = group["browserAccessibility"][tag]["role"]
            native = {"TextInput":"textbox", "Button":"button", "Select":"combobox"}.get(box["nativeRole"])
            if tag!="button" and box["nativeValue"]!=box["referenceValue"]:
                open_cases.append(f"{name} {theme} {tag}: accessible value differs")
            if box["label"]!=group["browserAccessibility"][tag]["name"]:
                open_cases.append(f"{name} {theme} {tag}: accessible name differs")
            if native != expected:
                open_cases.append(f"{name} {theme} {tag}: expected {expected}, received {native}")
        differences = []
        for state, tags in group["states"].items():
            for tag, metrics in tags.items():
                for sample in ("fill", "top", "bottom"):
                    a,b = metrics[sample]
                    if a != b:
                        differences.append(f"{tag}/{state}/{sample}")
        if differences:
            open_cases.append(f"{name} {theme}: differing color samples: " + ", ".join(differences))
    if report["gate"]["status"] != "passed":
        open_cases.append(name + ": pilot checks open")

for name in ("button-appearances", "button-icons", "button-sizes", "field-sizes",
             "field-appearances", "field-ink", "theme-pilots", "locales", "contracts-quickjs","contracts-v8", "select-keys", "select-tab", "css-paint", "css-border", "events-quickjs", "events-v8"):
    report = read(name)
    reports[name] = report
    verify_files(name, report["sources"])

names = read("button-names")
verify_files("button-names",names["sources"])
if names["labels"] != ["Save","Send"]:
    open_cases.append("Button accessible names: default or override mismatch")

variants = read("react-variants")
verify_files("react-variants", {"tools/reference/" + k:v for k,v in variants["sources"].items()})
for name in ("button-sizes", "field-sizes"):
    if reports[name]["reference"] != digest(catalog / "react-variants.json"):
        failures.append(f"{name}: reference hash mismatch")
for name, key, expected in [("button-icons","results",24), ("button-appearances","themes",26),
                            ("field-appearances","cases",32), ("theme-pilots","cases",32)]:
    groups = reports[name][key]
    if sum(len(records) for records in groups.values()) != expected:
        failures.append(name + ": incomplete measurements")
    for theme, records in groups.items():
        for case, result in records.items():
            if result.get("maxError", result.get("maxEdgeError", 0)) > 1:
                failures.append(f"{name}: {theme} {case} geometry")
            if any(a != b for a,b in result.get("samples",{}).values()):
                failures.append(f"{name}: {theme} {case} color")
            if name == "button-icons":
                a,b = result["browser"],result["native"]
                if a["position"] != b["position"] or abs(a["gap"]-b["gap"]) > 1:
                    failures.append(f"{name}: {theme} {case} position")
scopes = {"Web","Teams","Teams v2.1","High contrast"}
groups = reports["theme-pilots"]["cases"]
if set(groups) != {"light1","light2","dark1","dark2"}:
    failures.append("theme-pilots: incomplete scale or appearance coverage")
for key, cases in groups.items():
    if set(cases) != scopes | {label+" name" for label in scopes}:
        failures.append(f"theme-pilots: {key} incomplete labels")
    for label, result in cases.items():
        if set(result["samples"]) != {"canvas","fill","bottom"}:
            failures.append(f"theme-pilots: {key} {label} missing samples")
        reference, native = result["peakContrast"]
        if native < 4.5 <= reference:
            open_cases.append(f"{key} {label}: low peak text contrast ({native})")
ink = reports["field-ink"]["results"]
if set(ink) != set(reports["field-sizes"]["results"]):
    failures.append("field-ink: missing field size cases")
for case, result in ink.items():
    for field in ("startDelta","topDelta","bottomDelta"):
        if abs(result[field]) > 1:
            open_cases.append(f"field-ink {case} {field}: {result[field]}px")
for name, count in (("button-sizes",16), ("field-sizes",32)):
    results = reports[name]["results"]
    if len(results) != count or any(item["maxError"]>1 for item in results.values()):
        failures.append(name + ": incomplete or out-of-tolerance dimensions")
for name, total in (("popup",6),("contrast",30),("editor",8)):
    report = read(name)
    verify_files(name,report["sources"])
    if name=="contrast":
        for scale in ("1","2"):
            hashes = report["hashes"][scale]
            if len(hashes)!=10 or any(len(h)!=5 or len(set(h))!=1 for h in hashes.values()):
                failures.append("contrast: incomplete or unstable frames at "+scale)
            series = report["frames"][scale]
            if len(series)!=5 or [f["sha256"] for f in series]!=hashes["rest"]:
                failures.append("contrast: unstable disabled reference at "+scale)
    if len(report["cases"]) != total:
        failures.append(name+": missing cases")
    for key, item in report["cases"].items():
        if name in ("popup","editor"):
            if item["firstFailure"]:
                open_cases.append(f"{name} {key}: {item['firstFailure']}")
        elif item["maxError"]>1 or any(a!=b for a,b in item["samples"].values()):
            open_cases.append(f"high contrast {key}: {item['differences']}")
for label in ("css-paint","css-border"):
    probe = reports[label]
    if set(probe["states"]) != {"rest","focus","press","direct"}:
        failures.append(label+": incomplete paint matrix")
    for state, samples in probe["states"].items():
        for part,(web,native) in samples.items():
            if web != native:
                if label=="css-paint" and part=="border" and "auto" in probe["computed"][state]["outline"]:
                    print(f"PLATFORM {state} default outline: {web} vs {native}")
                else:
                    open_cases.append(f"{label} {state}/{part}: {web} vs {native}")
tab = reports["select-tab"]["cases"]
if set(tab) != {prefix+key for prefix in ("","Space ","Space ArrowDown ") for key in ("Tab","Shift+Tab")}:
    failures.append("select-tab: missing focus transitions")
sequences = json.loads(Path("examples/fields/keys.json").read_text())
if set(sequences) != set(reports["select-keys"]["cases"]):
    failures.append("select-keys: incomplete key matrix")
for case, item in reports["select-keys"]["cases"].items():
    if item["reference"]["keys"] != sequences.get(case):
        failures.append(f"select-keys: {case} wrong reference")
    if not item["firstFailure"] and not item["nativeFocusVerified"]:
        failures.append(f"select-keys: {case} missing focus verification")
for engine in ("quickjs","v8"):
    toggle = read("switch-"+engine)
    verify_files("switch-"+engine,toggle["sources"])
    if (toggle["engine"]!=engine or toggle["version"]!="9.75.0"
            or set(toggle["cases"])!={"light-1","light-2","dark-1","dark-2"}):
        failures.append(engine+": invalid Switch matrix")
    for key,result in toggle["cases"].items():
        if result["assertions"]!=35 or len(result["geometry"])!=20 or set(result["states"])!={"rest","hover","press","checked","focus","enter","space"}:
            failures.append(engine+": incomplete Switch matrix "+key)
        for state,item in result["states"].items():
            frames = item["reference"]["hashes"]
            if len(frames)!=5 or len(set(frames))!=1 or len(item["samples"])!=15:
                failures.append(engine+": missing Switch samples "+key+" "+state)
    if toggle["issues"]:
        open_cases.append(engine+": Switch differences "+str(len(toggle["issues"])))
    progress = read("progress-"+engine)
    verify_files("progress-"+engine,progress["sources"])
    if (progress["version"]!="9.75.0" or progress["engine"]!=engine or
            set(progress["cases"])!={"light-1","light-2","dark-1","dark-2"}):
        failures.append(engine+": invalid ProgressBar matrix")
    if progress["issues"]:
        open_cases.append(engine+": ProgressBar differences "+str(len(progress["issues"])))
    for key,states in progress["cases"].items():
        if [state["rows"][0]["reference"]["value"] for state in states]!=["25","50","75","100","100"]:
            failures.append(engine+": incomplete ProgressBar updates "+key)
        for state in states:
            if len(state["frames"])!=5 or len(set(state["frames"]))!=1 or len(state["rows"])!=6:
                failures.append(engine+": incomplete ProgressBar frames "+key)
                expected = []
                for row in state["rows"]:
                    item = row["reference"]
                    expected.append({"assertSemantics":dict(label=item["name"],role="ProgressBar",
                        valueMin=item["min"],valueMax=item["max"],valueNow=float(item["value"]))})
                if state["semantics"]!=expected:
                    failures.append(engine+": invalid progress range "+key)
            for row in state["rows"]:
                a,b = row["fillWidths"]
                if row["edgeError"]>1 or abs(a-b)>int(key[-1]) or row["samples"][0]!=row["samples"][1]:
                    open_cases.append(engine+": ProgressBar fill "+key)
    field = read("field-"+engine)
    verify_files("field-"+engine,field["sources"])
    matrix = {f"{t}-{r}-{o}" for t in ("light","dark") for r in (1,2) for o in ("vertical","horizontal")}
    if field["engine"]!=engine or field["version"]!="9.75.0" or set(field["cases"])!=matrix:
        failures.append(engine+": invalid Field matrix")
    if field["issues"]:
        open_cases.append(engine+": Field differences "+str(len(field["issues"])))
    for key,case in field["cases"].items():
        if (len(case["frames"])!=5 or len(set(case["frames"]))!=1 or len(case["rows"])!=5
                or sum(len(r["boxes"]) for r in case["rows"])!=24
                or len(case["steps"])!=41 or len({e["site"] for e in case["events"]})!=5
                or [(e["name"],e["args"]) for e in case["events"]]!=[("update:modelValue",[c]) for c in "ABCDE"]):
            failures.append(engine+": incomplete Field evidence "+key)
        for row in case["rows"]:
            if set(row["boxes"])!={name for name,data in row["reference"].items() if data}:
                failures.append(engine+": missing Field boxes "+key)
            if any(b["error"]>1 for b in row["boxes"].values()) or len(row["samples"])!=3 or any(
                    a!=b for a,b in row["samples"]):
                open_cases.append(engine+": Field geometry or fill "+key)
    for suite in ("typography","text"):
        typography = read(suite+"-"+engine)
        verify_files(suite+"-"+engine,typography["sources"])
        presets = {name[0].upper()+name[1:] for name in read("themes")["typography"]}
        if suite=="text":
            presets = {f"Size {n}" for n in range(100,1001,100)} | {"regular","medium","semibold","bold"}
        count = 14 if suite=="text" else 17
        if (typography["engine"]!=engine or typography["version"]!="9.75.0" or len(presets)!=count
                or set(typography["cases"])!={"light-1","light-2","dark-1","dark-2"}):
            failures.append(engine+": unexpected "+suite+" matrix")
        for key,case in typography["cases"].items():
            if (len(case["frames"])!=5 or len(set(case["frames"]))!=1 or len(case["rows"])!=count
                    or {step["assertStyle"]["label"] for step in case["styles"]}!=presets
                    or {row["reference"]["text"] for row in case["rows"]}!=presets):
                failures.append(engine+": incomplete "+suite+" evidence "+key)
            for row in case["rows"]:
                if max(row["inkError"],row["edgeError"])>1:
                    open_cases.append(engine+": "+suite+" "+key+" "+row["reference"]["text"])
    dialog=read("dialog-"+engine)
    verify_files("dialog-"+engine,dialog["sources"])
    web_dialog=read("dialog-react")
    if (dialog["engine"]!=engine or dialog["version"]!="9.75.0" or web_dialog["version"]!="9.75.0"
            or set(dialog["cases"])!={"light-1","light-2","dark-1","dark-2"}):
        failures.append(engine+": invalid dialog matrix")
    for key,trace in dialog["cases"].items():
        refs=web_dialog["cases"][key]
        if len(trace)!=10 or len(refs)!=10 or refs[-1].get("focusHistory")!=[None]*3:
            failures.append(engine+": incomplete dialog trace "+key)
            continue
        for sample,ref in zip(trace,refs):
            if sample["action"]!=ref["action"]:
                failures.append(engine+": incorrect dialog sequence "+key)
            if ref["open"] and (ref["modal"]!="true" or ref["title"]!="Save changes?"):
                failures.append(engine+": missing browser dialog semantics")
            if not sample["ok"] or sample["events"]!=[change[0] for change in ref["changes"]]:
                open_cases.append(engine+": dialog "+key+" "+sample["action"])
        frames=refs[1]["frames"]
        if len(frames)!=5 or len(set(frames))!=1 or set(trace[1].get("samples",{}))!={"backdrop","surface","primary"}:
            failures.append(engine+": missing dialog samples "+key)
    if dialog["issues"] and not any(msg.startswith(engine+": dialog ") for msg in open_cases):
        open_cases.append(engine+": dialog differences "+str(len(dialog["issues"])))
    relations=read("relations-"+engine)
    verify_files("relations-"+engine,relations["sources"])
    web=read("relations-react")
    if (relations["engine"]!=engine or relations["version"]!="9.75.0"
            or set(relations["cases"])!={"dynamic","tab","outside","sibling","escape"}):
        failures.append(engine+": missing relationship cases")
    for name,count in (("dynamic",7),("tab",5),("outside",5),("sibling",5),("escape",6)):
        samples=relations["cases"][name]
        refs=web["cases"][name]
        if len(samples)!=count or len(refs)!=count:
            failures.append(engine+": incomplete relationship trace "+name)
        if name!="dynamic":
            pointer=name in ("outside","sibling")
            levels=["root"] if pointer else ["child","root"]
            expected_focus="Actions" if name in ("escape","outside") else "After"
            if refs[-1]["depth"]!=0 or refs[-1]["focus"]!=expected_focus or refs[-1]["closed"]!=levels:
                failures.append(name+": changed React dismissal reference")
            for ref in refs:
                expected_triggers=[{"label":"Actions","expanded":"true" if ref["depth"] else None,"popup":"menu"},
                                   {"label":"More","expanded":"true" if ref["depth"]==2 else "false","popup":"menu"}
                                   if ref["depth"] else None]
                if ref["triggers"]!=expected_triggers:
                    failures.append(name+": inconsistent React trigger attributes")
                notifications=ref["notifications"]
                if [n["level"] for n in notifications]!=ref["closed"] or any(
                    (n["reason"],n["event"])!=(("clickOutside","click") if pointer else ("menuPopoverKeyDown","keydown"))
                    for n in notifications):
                    failures.append(name+": unexpected React close cause")
        for sample,ref in zip(samples,refs):
            if sample["action"]!=ref["action"]:
                failures.append(engine+": unexpected relationship action "+name)
            if not sample["ok"] or sample.get("closed")!=ref.get("closed"):
                open_cases.append(engine+": relationship trace "+name+" "+sample["action"])
            if name!="dynamic" and sample["ok"]:
                expected=[dict(label=t["label"],expanded=t["expanded"]=="true",popup=t["popup"]=="menu")
                          for t in ref["triggers"] if t]
                if sample["visible"]!=[ref["depth"]>=1,ref["depth"]>=2] or sample["focus"]!=ref["focus"]:
                    open_cases.append(engine+": menu focus or visibility "+name+" "+sample["action"])
                if sample["triggers"]!=expected:
                    open_cases.append(engine+": menu trigger state "+name+" "+sample["action"])
    try:
        observed=dynamic_issues(relations["cases"]["dynamic"],web["cases"]["dynamic"],relations["dynamicSteps"])
        if observed!=[issue for issue in relations["issues"] if issue[0]=="dynamic"]:
            failures.append(engine+": missing Field lifetime differences")
        if observed:
            open_cases.append(engine+": dynamic Field differences "+str(len(observed)))
    except (KeyError,ValueError) as error:
        failures.append(engine+": invalid Field lifetime evidence "+str(error))
    links=read("field-links-"+engine)
    verify_files("field-links-"+engine,links["sources"])
    refs=read("field-links-react")["rows"]
    if set(links.get("activation", {})) != set(links["cases"]):
        failures.append(engine+": missing Field label activation evidence")
    for key, item in links.get("activation", {}).items():
        for method in ("named", "pointer"):
            if item.get(method) is not True:
                open_cases.append(f"{engine}: {key} Field label {method} activation")
    if set(links["cases"])!={"light-1","light-2","dark-1","dark-2"} or links["engine"]!=engine:
        failures.append(engine+": incomplete field link matrix")
    for key,controls in links["cases"].items():
        if len(controls)!=2 or len({n["elementId"] for n in controls if n["elementId"]})!=2:
            failures.append(engine+": missing independent controls "+key)
        for control,ref in zip(controls,refs):
            if any(control[k]!=ref[k] for k in ("required","invalid","description")):
                open_cases.append(engine+": Field associations "+key)
    reference=read("menu-advanced-react")
    for mode in ("local","controlled","locked","nested"):
        name=f"menu-{mode}-{engine}"
        menu=read(name)
        verify_files(name,menu["sources"])
        keys={mode+"-"+suffix for suffix in ("light-1","light-2","dark-1","dark-2")}
        if set(menu["cases"])!=keys or menu["engine"]!=engine or menu["version"]!="9.75.0":
            failures.append(name+": incomplete matrix")
        for key,states in menu["cases"].items():
            expected=reference["cases"][key]
            if len(states)!=len(expected) or len(states)!=(9 if mode=="nested" else 5):
                failures.append(name+": missing states "+key)
            for actual,ref in zip(states,expected):
                if actual["action"]!=ref["action"]:
                    failures.append(name+": incorrect trace "+key)
                if actual.get("failure") or actual["events"]!=ref["events"]:
                    open_cases.append(name+": interaction "+key)
                if "frames" in ref and not actual.get("failure"):
                    if len(ref["frames"])!=5 or len(set(ref["frames"]))!=1 or not actual.get("native"):
                        failures.append(name+": missing frame evidence "+key)
                    if mode=="nested":
                        for item in ("More","Save"):
                            for edge in ("outer","edge","fill"):
                                a,b=actual[item+"-"+edge]
                                if a!=b and not menu["issues"]:
                                    failures.append(name+": missing focus differences")
        if menu["issues"]:
            open_cases.append(name+": differences "+str(len(menu["issues"])))
    groups = read("groups-"+engine)
    verify_files("groups-"+engine,groups["sources"])
    if (groups["engine"]!=engine or groups["version"]!="9.75.0"
            or set(groups["cases"])!={"light-1","light-2","dark-1","dark-2"}):
        failures.append(engine+": invalid grouped commands matrix")
    for key,case in groups["cases"].items():
        scale = int(key.split("-")[1])
        trace = case["states"]
        if list(trace)!=["rest","hover","press","release","disabled","send"] or len(case["geometry"])!=9:
            failures.append(engine+": incomplete grouped commands trace "+key)
            continue
        rows = trace["rest"]["reference"]["rows"]
        for box,row in zip(case["geometry"],rows,strict=True):
            if any(abs(box[d]-row[d])>1 for d in ("x","y","width","height")):
                open_cases.append(engine+": menu group geometry "+key)
        for name,item in trace.items():
            ref = item["reference"]
            if len(ref["hashes"])!=5 or len(set(ref["hashes"]))!=1 or len(item["samples"])!=7:
                failures.append(engine+": incomplete menu group samples "+key+" "+name)
                continue
            expected = {"release":["Copy"],"disabled":["Copy"],"send":["Copy","Send"]}.get(name,[])
            if ref["commands"]!=expected or item["commands"]!=expected:
                open_cases.append(engine+": grouped command order "+key+" "+name)
            for i,sample in enumerate(item["samples"]):
                if i==3:
                    divider = ref["rows"][4]
                    rgb = [int(c) for c in divider["stroke"][4:-1].split(",")]
                    count = divider["width"]*divider["height"]*scale**2
                    if sample["stroke"]!=[[[count,rgb]]]*2:
                        open_cases.append(engine+": menu divider "+key+" "+name)
                else:
                    ink = sample["ink"]
                    if (sample["fills"][0]!=sample["fills"][1] or len(ink)!=2 or not all(ink)
                            or max(abs(a-b) for a,b in zip(*ink,strict=True))>scale):
                        open_cases.append(engine+": grouped item "+key+" "+name+" "+sample["text"])
    if groups["issues"]:
        open_cases.append(engine+": grouped menu differences "+str(len(groups["issues"])))
    motion = read("accordion-motion-"+engine)
    verify_files("accordion-motion-"+engine,motion["sources"])
    expected_keys = {"light-1","light-2","dark-1","dark-2"}
    if motion["engine"]!=engine or motion["version"]!="9.75.0" or set(motion["cases"])!=expected_keys:
        failures.append(engine+": incomplete motion matrix")
    for key,measurements in motion["cases"].items():
        if [(i["phase"],i["reference"]["time"]) for i in measurements]!=[
            (phase,time) for phase in ("close","open") for time in (0,50,100,150,200)]:
            failures.append(engine+": missing motion samples "+key)
        if any(abs(i["height"]-i["reference"]["height"])>1 for i in measurements) and not motion["issues"]:
            failures.append(engine+": missing motion differences "+key)
    if motion["issues"]:
        open_cases.append(engine+": accordion motion differences "+str(len(motion["issues"])))
    toggle = read("toggle-"+engine)
    toggle_ref = read("toggle-react")
    verify_files("toggle-"+engine,toggle["sources"])
    if (toggle["engine"]!=engine or toggle["version"]!="9.75.0" or toggle_ref["version"]!="9.75.0"
            or set(toggle["cases"])!=expected_keys or set(toggle_ref["cases"])!=expected_keys):
        failures.append(engine+": incomplete ToggleButton matrix")
    for key,case in toggle["cases"].items():
        reference = toggle_ref["cases"][key]
        modes = {"rest","changed","hover","press","release"}
        if (set(case["states"])!=modes or set(reference["states"])!=modes or case["steps"]!=70
                or len(reference["trace"])!=6 or reference["clicks"]!=["Bold","Italic","Fixed","Bold"]):
            failures.append(engine+": incomplete ToggleButton sequence "+key)
        expected_events = []
        for name,value in zip(reference["clicks"],(True,False,True,False),strict=True):
            expected_events.extend([["pressed",name],["update:checked",value]])
        if case["events"]!=expected_events:
            open_cases.append(engine+": toggle activation "+key)
        for mode,state in case["states"].items():
            web_state = reference["states"][mode]
            if (len(web_state["hashes"])!=5 or len(set(web_state["hashes"]))!=1
                    or len(web_state["rows"])!=10 or len(state["rows"])!=10 or state["differentPixels"]<0):
                failures.append(engine+": incomplete ToggleButton state "+key+" "+mode)
                continue
            if state["differentPixels"]:
                open_cases.append(engine+": ToggleButton raster "+key+" "+mode)
            if any(a["checked"]!=b["checked"] for a,b in zip(state["rows"],web_state["rows"],strict=True)):
                open_cases.append(engine+": ToggleButton accessibility "+key+" "+mode)
            for row,web_row in zip(state["rows"],web_state["rows"],strict=True):
                if row["label"]!=web_row["label"] or set(row["samples"])!={"border","inner","fill"}:
                    failures.append(engine+": incomplete ToggleButton samples "+key+" "+mode)
                if row["edgeError"]>1 or any(a!=b for a,b in row["samples"].values()):
                    open_cases.append(engine+": ToggleButton surface "+key+" "+mode+" "+row["label"])
    compound = read("compound-"+engine)
    compound_ref = read("compound-react")
    verify_files("compound-"+engine,compound["sources"])
    if (compound["engine"]!=engine or compound["version"]!="9.75.0" or compound_ref["version"]!="9.75.0"
            or set(compound["cases"])!=expected_keys or set(compound_ref["cases"])!=expected_keys):
        failures.append(engine+": incomplete CompoundButton matrix")
    for key,case in compound["cases"].items():
        refcase = compound_ref["cases"][key]
        modes = {"rest","focus","hover","press"}
        if (set(case["states"])!=modes or set(refcase["states"])!=modes or len(case["boxes"])!=8
                or case["steps"]!=85 or len(refcase["trace"])!=5):
            failures.append(engine+": incomplete CompoundButton actions "+key)
        if case["events"]!=refcase["actions"] or any(r["edgeError"]>1 for r in case["boxes"]):
            open_cases.append(engine+": CompoundButton layout or activation "+key)
        for mode,state in case["states"].items():
            reference = refcase["states"][mode]
            if (len(reference["hashes"])!=5 or len(set(reference["hashes"]))!=1
                    or len(reference["rows"])!=8 or len(state["styles"])!=16
                    or len(state["samples"])!=16 or state["differentPixels"]<0):
                failures.append(engine+": incomplete CompoundButton state "+key+" "+mode)
            if (state["differentPixels"] or any(a!=b for a,b in state["samples"].values())
                    or any(issue[:2]==[key,mode] for issue in compound["issues"])):
                open_cases.append(engine+": CompoundButton "+key+" "+mode)
    button = read("menu-button-"+engine)
    button_ref = read("menu-button-react")
    verify_files("menu-button-"+engine,button["sources"])
    if (button["engine"] != engine or button["version"] != "9.75.0" or button_ref["version"] != "9.75.0"
            or set(button["cases"]) != expected_keys or set(button_ref["cases"]) != expected_keys):
        failures.append(engine+": incomplete MenuButton matrix")
    for key,case in button["cases"].items():
        expected = button_ref["cases"][key]
        if (len(expected["hashes"]) != 5 or len(set(expected["hashes"])) != 1
                or len(expected["rows"]) != 10 or len(expected["trace"]) != 7
                or case["steps"] != 1 + 3*len(expected["trace"])
                or [r["label"] for r in case["rows"]] != [r["label"] for r in expected["rows"]]):
            failures.append(engine+": incomplete MenuButton case "+key)
        if (case["commands"] != expected["trace"][-1]["commands"] or case["differentPixels"]
                or any(r["edgeError"]>1 or any(r[k][0]!=r[k][1] for k in ("border","fill")) for r in case["rows"])
                or any(issue[0]==key for issue in button["issues"])):
            open_cases.append(engine+": MenuButton "+key)
    button = read("split-button-"+engine)
    button_ref = read("split-button-react")
    verify_files("split-button-"+engine,button["sources"])
    if (button["engine"] != engine or button["version"] != "9.75.0" or button_ref["version"] != "9.75.0"
            or set(button["cases"]) != expected_keys or set(button_ref["cases"]) != expected_keys):
        failures.append(engine+": incomplete SplitButton matrix")
    for key,case in button["cases"].items():
        expected = button_ref["cases"][key]
        if (len(expected["hashes"]) != 5 or len(set(expected["hashes"])) != 1
                or len(expected["rows"]) != 20 or len(expected["trace"]) != 9
                or case["steps"] != 1 + 3*len(expected["trace"])
                or [r["label"] for r in case["rows"]] != [r["label"] for r in expected["rows"]]):
            failures.append(engine+": incomplete SplitButton case "+key)
        if any(r["separator"][0]!=r["separator"][1] for r in case["rows"][::2]):
            open_cases.append(engine+": SplitButton separators "+key)
        if (case["commands"] != expected["trace"][-1]["commands"] or case["differentPixels"]
                or any(r["edgeError"]>1 or any(r[k][0]!=r[k][1] for k in ("border","fill")) for r in case["rows"])
                or any(issue[0]==key for issue in button["issues"])):
            open_cases.append(engine+": SplitButton "+key)
    keys = read("menu-keys-"+engine)
    verify_files("menu-keys-"+engine,keys["sources"])
    if keys["engine"]!=engine or keys["version"]!="9.75.0" or set(keys["cases"])!=expected_keys:
        failures.append(engine+": incomplete menu keyboard matrix")
    key_ref = read("menu-keys-react")
    for key,tests in keys["cases"].items():
        if set(tests)!={"before","tab","reverse","cycle","space","disabled"}:
            failures.append(engine+": incomplete menu keys "+key)
        for name,test in tests.items():
            ref = key_ref["cases"][name]
            if not test.get("failure") and test["steps"]!=3*len(ref):
                failures.append(engine+": incomplete menu key sequence "+key+" "+name)
            if (test.get("failure") or test.get("events")!=ref[-1]["events"]) and not keys["issues"]:
                failures.append(engine+": missing menu key differences "+key+" "+name)
    if keys["issues"]:
        open_cases.append(engine+": menu keyboard differences "+str(len(keys["issues"])))
    options = read("menu-choices-"+engine)
    verify_files("menu-choices-"+engine,options["sources"])
    if (options["engine"]!=engine or options["version"]!="9.75.0"
            or set(options["cases"])!={"light-1","light-2","dark-1","dark-2"}):
        failures.append(engine+": invalid menu choices matrix")
    for key,states in options["cases"].items():
        if list(states)!=["rest","Grid","Guides","clearGrid","Locked","Name","Date","repeat","Sync","space","enter"]:
            failures.append(engine+": incomplete selectable menu trace "+key)
        for name,item in states.items():
            ref = item["reference"]
            if len(ref["hashes"])!=5 or len(set(ref["hashes"]))!=1 or len(item["items"])!=6:
                failures.append(engine+": missing selectable menu reference "+key+" "+name)
            if item["events"]!=ref["events"]:
                open_cases.append(engine+": menu selection order "+key+" "+name)
            for row,measurement in zip(ref["rows"],item["items"],strict=True):
                role = {"menuitemcheckbox":"MenuItemCheckbox","menuitemradio":"MenuItemRadio"}[row["role"]]
                if measurement["semantics"]!=[role,row["checked"],row["disabled"],row["focused"]]:
                    open_cases.append(engine+": selectable menu semantics "+key+" "+name)
                if measurement["error"]>1:
                    open_cases.append(engine+": selectable menu bounds "+key+" "+name)
    if options["issues"]:
        open_cases.append(engine+": selectable menu differences "+str(len(options["issues"])))
    menu = read("menu-"+engine)
    verify_files("menu-"+engine, menu["sources"])
    if (menu["engine"]!=engine or menu["version"]!="9.75.0"
            or set(menu["cases"])!={"light-1","light-2","dark-1","dark-2"}):
        failures.append(engine+": invalid menu matrix")
    observed_menu = []
    for key,states in menu["cases"].items():
        if list(states)!=["rest","Actions","ArrowDown","ArrowUp","Escape","reopen","Copy","outsideOpen","After"]:
            failures.append(engine+": incomplete menu trace "+key)
        for name,item in states.items():
            ref = item["reference"]
            opened = name in ("Actions","ArrowDown","ArrowUp","reopen","outsideOpen")
            if (len(ref["hashes"])!=5 or len(set(ref["hashes"]))!=1
                    or len(item["checks"])!=(11 if opened else 5)):
                failures.append(engine+": incomplete menu samples "+key+" "+name)
            if item["events"]!=ref["events"]:
                observed_menu.append([key,name,"events"])
            for part,pair in item["visual"].items():
                if part in ("Actions","After"):
                    if not all(pair) or max(abs(a-b) for a,b in zip(*pair))>int(key[-1]):
                        observed_menu.append([key,name,part])
                elif pair[0]!=pair[1]:
                    observed_menu.append([key,name,part])
            roles = [check["expected"]["assertSemantics"]["role"] for check in item["checks"]
                     if "assertSemantics" in check["expected"]]
            if roles!=["Button"]+["MenuItem"]*(3 if opened else 0):
                failures.append(engine+": missing menu role assertions "+key+" "+name)
            for check in item["checks"]:
                if check["failure"]:
                    observed_menu.append([key,name,check["expected"]])

    if observed_menu!=menu["issues"]:
        failures.append(engine+": inconsistent menu differences")
    if menu["issues"]:
        open_cases.append(engine+": menu differences "+str(len(menu["issues"])))
    for multiple in (False,True):
        fixture = "accordion-multiple" if multiple else "accordion"
        disclosure = read(fixture+"-"+engine)
        verify_files(fixture+"-"+engine,disclosure["sources"])
        if (disclosure["engine"]!=engine or disclosure["version"]!="9.75.0"
                or set(disclosure["cases"])!={"light-1","light-2","dark-1","dark-2"}):
            failures.append(engine+": invalid "+fixture+" matrix")
        sequence = (["rest","open","repeat","two","closeFirst","keepSecond","disabled","account",
                     "display","closeDisplay","closeAccount"] if multiple else
                    ["rest","repeat","switch","disabled","collapse","expand","tab","space","enter"])
        for key,case in disclosure["cases"].items():
            if (len(case["geometry"])!=(12 if multiple else 14) or case["steps"]!=(249 if multiple else 194)
                    or list(case["states"])!=sequence):
                failures.append(engine+": incomplete "+fixture+" matrix "+key)
            for item in case["states"].values():
                frames = item["reference"]["hashes"]
                if len(frames)!=5 or len(set(frames))!=1 or len(item["icons"])!=6:
                    failures.append(engine+": incomplete "+fixture+" samples "+key)
            expected = []
            for group_name,value,opened in case["states"][sequence[-1]]["reference"]["events"]:
                expected.extend([["update:modelValue",[opened]],["update:"+group_name,[opened]],["toggle",[value,opened]]])
            if [[e["name"],e["args"]] for e in case["events"]]!=expected:
                open_cases.append(engine+": "+fixture+" activation "+key)
        if disclosure["issues"]:
            open_cases.append(engine+": "+fixture+" differences "+str(len(disclosure["issues"])))
    crumbs = read("breadcrumb-"+engine)
    verify_files("breadcrumb-"+engine,crumbs["sources"])
    if (crumbs["engine"]!=engine or crumbs["version"]!="9.75.0"
            or set(crumbs["cases"])!={"light-1","light-2","dark-1","dark-2"}):
        failures.append(engine+": invalid breadcrumb matrix")
    for key,case in crumbs["cases"].items():
        if (len(case["geometry"])!=20 or len(case["arrows"])!=8 or set(case["states"])!={
                "rest","hover","press","release","current","tab","enter","space","next"}):
            failures.append(engine+": incomplete breadcrumb matrix "+key)
        if [(e["name"],e["args"]) for e in case["events"]]!=[("pressed",[v]) for v in ("Files","Home","Home")]:
            open_cases.append(engine+": breadcrumb activation "+key)
        if case["arrows"]!=[["right","right"]]*6+[["left","left"]]*2:
            open_cases.append(engine+": breadcrumb direction "+key)
        for item in case["states"].values():
            frames = item["reference"]["hashes"]
            if len(frames)!=5 or len(set(frames))!=1 or len(item["samples"])!=12:
                failures.append(engine+": incomplete breadcrumb samples "+key)
    if crumbs["issues"]:
        open_cases.append(engine+": breadcrumb differences "+str(len(crumbs["issues"])))
    tabs = read("tabs-"+engine)
    verify_files("tabs-"+engine,tabs["sources"])
    if (tabs["engine"]!=engine or tabs["version"]!="9.75.0"
            or set(tabs["cases"])!={"light-1","light-2","dark-1","dark-2"}):
        failures.append(engine+": invalid tabs matrix")
    for key,case in tabs["cases"].items():
        if (case["lists"]!=["medium","small","large","vertical"] or len(case["geometry"])!=32 or len(case["keyboard"]["reference"])!=11
                or set(case["states"])!={"rest","hover","press","release","repeat","disabled","vertical"}):
            failures.append(engine+": incomplete tabs matrix "+key)
        for state,row in case["states"].items():
            frames = row["reference"]["hashes"]
            if len(frames)!=5 or len(set(frames))!=1 or len(row["samples"])!=16 or len(row["thickness"])!=16:
                failures.append(engine+": incomplete tab samples "+key+" "+state)
            if any(a!=b for a,b in row["samples"]+row["thickness"]):
                open_cases.append(engine+": tab indicator "+key+" "+state)
        names = ["update:modelValue","tabSelect","tabSelect","update:modelValue","tabSelect"]
        if [(e["name"],e["args"]) for e in case["pointer"]]!=[(n,["files"]) for n in names]:
            open_cases.append(engine+": tab activation "+key)
    if tabs["issues"]:
        open_cases.append(engine+": tab differences "+str(len(tabs["issues"])))
    group = read("radio-group-"+engine)
    verify_files("radio-group-"+engine,group["sources"])
    if (group["engine"]!=engine or group["version"]!="9.75.0"
            or set(group["cases"])!={"light-1","light-2","dark-1","dark-2"}):
        failures.append(engine+": invalid RadioGroup matrix")
    for key,case in group["cases"].items():
        frames = case["reference"]["hashes"]
        if (case["groups"]!=["vertical","horizontal","horizontal-stacked"] or len(frames)!=5 or len(set(frames))!=1 or len(case["geometry"])!=36
                or len(case["reference"]["trace"])!=10 or len(case["reference"]["pointer"])!=6):
            failures.append(engine+": incomplete RadioGroup evidence "+key)
        for path,count in (("pointer",90),("trace",140),("arrows",57)):
            if not case[path]["firstFailure"] and case[path]["steps"]!=count:
                failures.append(engine+": incomplete RadioGroup steps "+path)
    if group["issues"]:
        open_cases.append(engine+": RadioGroup differences "+str(len(group["issues"])))
    for mode in ("binary","mixed"):
        sample = "checkbox-"+mode+"-"+engine
        check = read(sample)
        if set(check.get("activation", {})) != set(check["cases"]):
            failures.append(sample+": incomplete activation comparison")
        for key, activation in check.get("activation", {}).items():
            if not (activation["named"] and activation["pointer"]):
                open_cases.append(sample+": label activation "+key)
        if checkbox_samples(check) != read("checkbox-samples").get(sample):
            failures.append(sample+": stale sample classification")
        verify_files(sample,check["sources"])
        if (check["engine"]!=engine or check["version"]!="9.75.0" or
                set(check["cases"])!={"light-1","light-2","dark-1","dark-2"}):
            failures.append(sample+": invalid state matrix")
        mismatches = []
        for key,states in check["cases"].items():
            if list(states)!=["rest","hover","press","checked","space","field","locked"]:
                failures.append(sample+": incomplete trace "+key)
                continue
            if states["rest"]["reference"]["rows"][0]["checked"]!=("mixed" if mode=="mixed" else False):
                failures.append(sample+": incorrect initial state "+key)
            for name,item in states.items():
                state = item["reference"]
                if (len(state["hashes"])!=5 or len(set(state["hashes"]))!=1
                        or len(item["comparisons"])!=4 or len(item["semantics"])!=4):
                    failures.append(sample+": incomplete evidence "+key+" "+name)
                expected = [["update:mixed",[False]]] if mode=="mixed" and state["changes"] else []
                expected += [[event,[v]] for v in state["changes"] for event in ("update:modelValue","change")]
                if item["events"]!=expected:
                    mismatches.append([key,name,"events",item["events"]])
                for row,comparison,step in zip(state["rows"],item["comparisons"],item["semantics"],strict=True):
                    label = step["assertSemantics"]["label"]
                    if step["assertSemantics"]!=dict(label=label,role="Checkbox",checked=row["checked"],
                                                       focused=row["focused"],disabled=row["disabled"]):
                        failures.append(sample+": incomplete semantics "+key+" "+name)
                    colors = comparison["colors"]
                    if comparison["error"]>1 or colors[0]!=colors[1]:
                        mismatches.append([key,name,label,comparison["error"],colors])
            if states["locked"]["reference"]["changes"]!=[True,False,True]:
                failures.append(sample+": unexpected reference activation "+key)
        if mismatches!=check["issues"]:
            failures.append(sample+": inconsistent difference ledger")
        if mismatches:
            open_cases.append(sample+": differences "+str(len(mismatches)))
    choices = read("choices-"+engine)
    verify_files("choices-"+engine,choices["sources"])
    if (choices["engine"]!=engine or choices["version"]!="9.75.0"
            or set(choices["cases"])!={"light-1","light-2","dark-1","dark-2"}):
        failures.append(engine+": invalid Checkbox and Radio matrix")
    for key,result in choices["cases"].items():
        if result["assertions"]!=54 or len(result["geometry"])!=18 or set(result["states"])!={
                "rest","hover","press","checked","focus","enter","space","select","repeat"}:
            failures.append(engine+": incomplete Checkbox and Radio matrix "+key)
        observed = [(e["name"],e["args"]) for e in result["events"]]
        expected = [(name,[value]) for value in (True,False,"second") for name in ("update:modelValue","change")]
        if observed!=expected:
            open_cases.append(engine+": choice events "+key)
        for state,item in result["states"].items():
            frames = item["reference"]["hashes"]
            if len(frames)!=5 or len(set(frames))!=1 or len(item["samples"])!=18:
                failures.append(engine+": missing choice samples "+key+" "+state)
    if choices["issues"]:
        open_cases.append(engine+": Checkbox and Radio differences "+str(len(choices["issues"])))
    batch = read("foundations-"+engine)
    verify_files("foundations-"+engine,batch["sources"])
    if (batch["engine"]!=engine or batch["version"]!="9.75.0"
            or set(batch["cases"])!={"light-1","light-2","dark-1","dark-2"}):
        failures.append(engine+": invalid foundations matrix")
    for key,case in batch["cases"].items():
        if (len(case["frames"])!=5 or len(set(case["frames"]))!=1 or len(case["styles"])!=5
                or [r["name"] for r in case["rows"]]!=["body","heading","icon","divider","badge","circle","square"]):
            failures.append(engine+": incomplete foundations "+key)
        for row in case["rows"]:
            if max(row["edgeError"],row["inkError"])>1:
                open_cases.append(engine+": foundation geometry "+key+" "+row["name"])
            if row["name"] in ("divider","badge","circle","square"):
                a,b = row["samples"]
                if a!=b:
                    open_cases.append(engine+": foundation color "+key+" "+row["name"])
    association = read("label-association-"+engine)
    label_web = read("label-association-react")
    verify_files("label-association-"+engine, association["sources"])
    keys = {"light-1","light-2","dark-1","dark-2"}
    if (association["engine"] != engine or association["version"] != "9.75.0"
            or label_web["version"] != "9.75.0" or set(association["cases"]) != keys
            or set(label_web["cases"]) != keys):
        failures.append(engine+": invalid label association matrix")
    for key, case in association["cases"].items():
        reference = label_web["cases"][key]
        if (len(reference["hashes"]) != 5 or len(set(reference["hashes"])) != 1
                or [t["action"] for t in reference["trace"]] != ["Permissions","Space","Restricted"]
                or set(case["traces"]) != {"named","pointer"} or case["differentPixels"] < 0):
            failures.append(engine+": incomplete label association "+key)
        for mode, trace in case["traces"].items():
            if trace != reference["trace"]:
                open_cases.append(engine+": RLabel "+mode+" "+key)
        if case["differentPixels"]:
            open_cases.append(engine+": RLabel pixels "+key)
    label = read("labels-"+engine)
    verify_files("labels-"+engine,label["sources"])
    if (label["engine"]!=engine or label["version"]!="9.75.0"
            or set(label["cases"])!={"light-1","light-2","dark-1","dark-2"}):
        failures.append(engine+": invalid Label matrix")
    for key,case in label["cases"].items():
        if (len(case["frames"])!=5 or len(set(case["frames"]))!=1 or len(case["rows"])!=7
                or len(case["styles"])!=10):
            failures.append(engine+": incomplete Label checks "+key)
        if any(max(row["edgeError"],row["inkError"])>1 for row in case["rows"]):
            open_cases.append(engine+": Label geometry "+key)
    contract = reports["contracts-"+engine]
    if contract["engine"]!=engine or set(contract["cases"])!={
            "button/test","fields/test","instances/test","model/test","updates/test","fields/updates"}:
        failures.append(engine+": incomplete contract matrix")
for name in ("contracts-quickjs","contracts-v8","select-keys","select-tab"):
    for case, result in reports[name]["cases"].items():
        if result["firstFailure"]:
            open_cases.append(f"{name}: {case}: {result['firstFailure']}")
matrix = json.loads(Path("examples/events/keyboard.json").read_text(encoding="utf8"))
for engine in ("quickjs","v8"):
    for control, cases in matrix.items():
        name = f"keyboard-{control}-{engine}"
        keyboard = read(name)
        verify_files(name,keyboard["sources"])
        if (set(keyboard["cases"]) != set(cases) or keyboard["version"] != "9.75.0"
                or keyboard["engine"] != engine):
            failures.append(name+": wrong reference or missing scenarios")
        for case, keys in cases.items():
            result = keyboard["cases"][case]
            trace = result["react"]
            if ([s["key"] for s in trace] != keys
                    or set(result["checks"]) != set(dict(scenarios(control,trace)))):
                failures.append(name+": incomplete steps for "+case)
            for field, check in result["checks"].items():
                if check["firstFailure"]:
                    open_cases.append(f"{name} {case} {field}: {check['firstFailure']}")
                elif not matches(control,trace,check["emissions"]):
                    failures.append(f"{name}: inconsistent emissions for {case} {field}")
for engine in ("quickjs","v8"):
    events = reports["events-"+engine]
    actions = json.loads(Path("examples/events/actions.json").read_text(encoding="utf8"))
    if events["engine"]!=engine or set(events["cases"]) != set(actions) or len(events["movement"]) != 6:
        failures.append(f"events-{engine}: incomplete action matrix")
    for item in events["movement"]:
        native = ["Save"] if item["nativeActivated"] else []
        if item["browser"]["events"] != native:
            open_cases.append(f"{engine} pointer movement: {item['browser']['dx']}px, return={item['browser']['back']}")
    for case, result in events["cases"].items():
        if [step["action"] for step in result["react"]] != actions.get(case) or set(result["checks"])!={"value","events"}:
            failures.append(f"events-{engine}: incomplete {case}")
        for field, failure in result["checks"].items():
            if failure:
                open_cases.append(f"events-{engine}: {case} {field}: {failure}")
for key, cases in reports["field-appearances"]["cases"].items():
    for case, result in cases.items():
        a,b = result["textSamples"]
        if a["lumaDelta"] * b["lumaDelta"] <= 0:
            open_cases.append(f"{key} {case}: opposite text luminance direction")
for key,tag,reason in reports["locales"]["failures"]:
    open_cases.append(f"{key}: {tag} {reason}")
widths = read("inline-widths")
verify_files("inline-widths",widths["sources"])
if set(widths["cases"])!={"1","2"}:
    failures.append("Incomplete intrinsic width scales")
for ratio,rows in widths["cases"].items():
    frames = widths["frames"][ratio]
    if len(rows)!=4 or len(frames)!=5 or len(set(frames))!=1:
        failures.append("Unstable or incomplete intrinsic reference "+ratio)
    for row in rows:
        for engine in ("quickjs","v8"):
            box = row[engine]["layout"]
            delta = [box[k]-row[k] for k in ("x","width")]
            delta.append(box["x"]+box["width"]-row["x"]-row["width"])
            if row[engine]["delta"]!=delta or not row[engine]["paint"]:
                failures.append("Incorrect intrinsic width record")
            if any(delta):
                open_cases.append(engine+": intrinsic width "+ratio+" "+row["text"])
for engine in ("quickjs","v8"):
    popover=read("popover-"+engine)
    popover_web=read("popover-react")
    verify_files("popover-"+engine,popover["sources"])
    if (popover["version"]!="9.75.0" or popover_web["version"]!="9.75.0" or popover["engine"]!=engine
            or set(popover["cases"])!={"light-1","light-2","dark-1","dark-2"}):
        failures.append("Invalid popover reference or matrix")
    for key,case in popover["cases"].items():
        refs=popover_web["cases"][key]
        rows=case["rows"]
        if (len(rows)!=10 or len(refs)!=10 or sum("frames" in r for r in refs)!=4
                or case.get("failure") or case["events"]!=refs[-1]["events"]):
            failures.append("Incomplete popover replay "+key)
        for i,(row,ref) in enumerate(zip(rows,refs)):
            label=f"{engine} popover {key} step {i+1}"
            if row["action"]!=ref["action"] or set(row["buttons"])!=set(ref["boxes"])-{"surface"}:
                failures.append(label+": missing button inspection")
            if row["focus"]!=[ref["focus"]]:
                open_cases.append(label+": focus")
            for name,button in row["buttons"].items():
                expected=ref["boxes"][name]
                if button["role"]!="Button" or (expected["expanded"] is not None and
                        button["expanded"]!=(expected["expanded"]=="true")):
                    open_cases.append(label+": trigger semantics "+name)
                if any(abs(button["bounds"][k]-expected[k])>1 for k in ("x","y","width","height")):
                    open_cases.append(label+": geometry "+name)
            if "frames" in ref:
                if (ref["role"]!="group" or len(ref["frames"])!=5 or len(set(ref["frames"]))!=1
                        or not row.get("native")):
                    failures.append(label+": incomplete capture")
                if row.get("changedPixels") != 0:
                    open_cases.append(label+": RGB difference")
                a,b=row["labelInk"]
                scale=int(key.split("-")[1])
                if not a or not b or max(abs(x-y) for x,y in zip(a,b,strict=True))>scale:
                    open_cases.append(label+": Review ink")
                if row["fill"][0]!=row["fill"][1]:
                    open_cases.append(label+": surface fill")
    drawer=read("drawer-"+engine)
    drawer_web=read("drawer-react")
    verify_files("drawer-"+engine,drawer["sources"])
    if (drawer["engine"]!=engine or drawer["version"]!="9.75.0" or drawer_web["version"]!="9.75.0"
            or set(drawer["cases"])!={"light-1","light-2","dark-1","dark-2"}):
        failures.append("Incomplete drawer matrix")
    for key,rows in drawer["cases"].items():
        refs=drawer_web["cases"][key]
        if len(rows)!=19 or len(refs)!=19 or sum("frames" in ref for ref in refs)!=7:
            failures.append("Incomplete drawer sequence "+key)
            continue
        for i,(row,ref) in enumerate(zip(rows,refs)):
            if row["action"]!=ref["action"]:
                failures.append("Unexpected drawer action "+key)
            if not row["ok"] or row["changes"]!=ref["changes"]:
                open_cases.append(f"{engine} drawer {key} step {i+1} {row['action']}")
            if "panel" in ref["boxes"]:
                if set(row["buttons"])!={"Close","Apply","Cancel"}:
                    failures.append("Missing drawer action bounds "+key)
                for label,button in row["buttons"].items():
                    if any(abs(button["bounds"][k]-ref["boxes"][label][k])>1 for k in ("x","y","width","height")):
                        open_cases.append("drawer geometry "+key+" "+label)
            if "frames" in ref:
                if len(ref["frames"])!=5 or len(set(ref["frames"]))!=1 or not row.get("native"):
                    failures.append("Missing drawer capture "+key)
                expected={"surface","primary"} if ref["action"]=="Full" else {"surface","primary","outside"}
                if set(row["colors"])!=expected:
                    failures.append("Incomplete drawer colors "+key)
                if any(a!=b for a,b in row["colors"].values()):
                    open_cases.append("drawer colors "+key+" "+ref["action"])
avatar_web = read("avatar-react")
for engine in ("quickjs","v8"):
    sample = "avatar-" + engine
    avatar = read(sample)
    verify_files(sample,avatar["sources"])
    if (avatar["engine"]!=engine or avatar["version"]!=avatar_web["version"] or avatar["version"]!="9.75.0"
            or set(avatar["cases"])!={"light-1","light-2","dark-1","dark-2"}):
        failures.append(sample + ": incomplete matrix")
    missing = 0
    differences = []
    for key,case in avatar["cases"].items():
        ref = avatar_web["cases"][key]
        scale = int(key[-1])
        if len(ref["hashes"])!=5 or len(set(ref["hashes"]))!=1 or len(case["rows"])!=48 or not case["image"]:
            failures.append(sample + ": incomplete capture " + key)
        for i,(row,web) in enumerate(zip(case["rows"],ref["rows"],strict=True)):
            if web["role"]!="img" or not web["label"]:
                failures.append(sample + ": incomplete web semantics")
            missing += row["role"]!="Image" or row["label"]!=web["label"]
            def avatar_edges(box):
                return box["x"],box["y"],box["x"]+box["width"],box["y"]+box["height"]
            delta = max(abs(a-b) for a,b in zip(avatar_edges(row["box"]),avatar_edges(web["box"])))
            ink_error = max(abs(a-b) for a,b in zip(*row["ink"]))/scale
            fill = list(map(int,web["fill"][4:-1].split(",")))
            if delta!=row["edgeError"] or ink_error!=row["inkError"]:
                failures.append(sample + ": inconsistent geometry")
            if row["fills"]!=[fill,fill]:
                differences.append([key,i,"interior",row["fills"]])
            if row["text"]!=web["text"] or max(delta,ink_error)>1 or row["samples"]!=[fill,fill]:
                differences.append([key,i,row["text"],delta,ink_error,row["samples"]])
    if differences!=avatar["issues"] or missing!=avatar["semanticsMissing"]:
        failures.append(sample + ": inconsistent results")
    if missing:
        open_cases.append(f"{sample} image role and name ({missing})")
    open_cases.extend(f"{sample} {case}" for case in differences)

edge_data = read("avatar-edges")
verify_files("avatar-edges",edge_data["sources"])
edge_differences = []
if set(edge_data["cases"])!={e+"-"+k for e in ("quickjs","v8") for k in avatar_web["cases"]}:
    failures.append("avatar-edges: incomplete matrix")
for name,rows in edge_data["cases"].items():
    engine,key = name.split("-",1)
    native = read("avatar-"+engine)["cases"][key]["rows"]
    scale = int(key[-1])
    for i,(row,ref,original) in enumerate(zip(rows,avatar_web["cases"][key]["rows"],native,strict=True)):
        fill = list(map(int,ref["fill"][4:-1].split(",")))
        points = [[144*(i%6)*scale+(a+c)//2,144*(i//6)*scale+b+scale] for a,b,c,d in original["ink"]]
        if row["points"]!=points or (ref["radius"]=="10000px")!=("outside" in row):
            failures.append(name+": inconsistent avatar samples")
        if row["fixed"]!=[fill,fill] or row.get("outside",0) or row.get("maxPhysicalDistance",0)>scale:
            edge_differences.append([name,i])
if edge_differences!=edge_data["issues"]:
    failures.append("avatar-edges: inconsistent verdict")
open_cases.extend(f"avatar-edges {case}" for case in edge_differences)

icon_web = read("avatar-icon-react")
for engine in ("quickjs","v8"):
    sample = "avatar-icon-"+engine
    report = read(sample)
    verify_files(sample,report["sources"])
    if (report["engine"]!=engine or report["version"]!=icon_web["version"] or report["version"]!="9.75.0"
            or set(report["cases"])!={"light-1","light-2","dark-1","dark-2"}):
        failures.append(sample+": incomplete matrix")
    differences = []
    for key,case in report["cases"].items():
        ref = icon_web["cases"][key]
        if len(ref["hashes"])!=5 or len(set(ref["hashes"]))!=1 or len(case["rows"])!=18 or not case["image"]:
            failures.append(sample+": incomplete capture "+key)
        for i,(row,web) in enumerate(zip(case["rows"],ref["rows"],strict=True)):
            if web["text"] or web["path"] not in Path("crates/rufluent/icons/RPerson.ruvue").read_text():
                failures.append(sample+": incorrect fallback")
            delta = max(abs(a-b) for field in ("box","icon")
                        for a,b in zip(avatar_edges(row[field]),avatar_edges(web[field])))
            extent = max(abs(a-b) for a,b in zip(*row["ink"]))/int(key[-1])
            fill = list(map(int,web["fill"][4:-1].split(",")))
            if delta!=row["edgeError"] or extent!=row["inkError"]:
                failures.append(sample+": inconsistent geometry")
            if max(delta,extent)>1 or row["samples"]!=[fill,fill]:
                differences.append([key,i,delta,extent,row["samples"]])
    if report["issues"]!=differences:
        failures.append(sample+": inconsistent verdict")
    open_cases.extend(f"{sample} {case}" for case in differences)

presence_web = read("presence-badge-react")
presence_source = Path("crates/rufluent/components/feedback/RPresenceBadge.ruvue").read_text()
presence_paths = [line.split('viewBox="')[1].split('"')[0:1] + [line.split(' d="')[1].split('"')[0]]
                  for line in presence_source.splitlines() if '<svg ' in line]
if len(presence_paths)!=40:
    failures.append("presence-badge: incomplete icon set")
for engine in ("quickjs","v8"):
    sample = "presence-badge-"+engine
    report = read(sample)
    verify_files(sample,report["sources"])
    if (report["engine"]!=engine or report["version"]!=presence_web["version"] or report["version"]!="9.75.0"
            or set(report["cases"])!={"light-1","light-2","dark-1","dark-2"}):
        failures.append(sample+": incomplete matrix")
    differences = []
    missing = 0
    for key,case in report["cases"].items():
        ref = presence_web["cases"][key]
        axes = {(w["status"],w["outOfOffice"],w["size"]) for w in ref["rows"]}
        if (len(axes)!=96 or len(ref["hashes"])!=5 or len(set(ref["hashes"]))!=1 or len(case["rows"])!=96
                or len(set(case["images"]))!=4 or len(case["fullCaptures"])!=3
                or len(set(case["fullCaptures"]))!=1 or len(case["fullCaptures"][0])!=64):
            failures.append(sample+": incomplete capture "+key)
        for i,(row,web) in enumerate(zip(case["rows"],ref["rows"],strict=True)):
            if (not 0<=row["asset"]<40 or presence_paths[row["asset"]]!=[web["viewBox"],web["path"]]
                    or web["role"]!="img" or not web["label"]):
                failures.append(sample+": incorrect icon or reference semantics")
            missing += row["role"]!="Image" or row["label"]!=web["label"]
            frame = web["box"]
            inset = 0 if web["size"]=="tiny" else 1
            inner = dict(x=frame["x"]+inset,y=frame["y"]+inset,width=frame["width"]-2*inset,height=frame["height"]-2*inset)
            delta = max(abs(a-b) for field,expected in (("box",frame),("icon",web["icon"]),("backing",inner))
                        for a,b in zip(avatar_edges(row[field]),avatar_edges(expected)))
            extent = max(abs(a-b) for a,b in zip(*row["ink"]))/int(key[-1])
            if delta!=row["edgeError"] or extent!=row["inkError"] or len(row["solidPixels"])!=2:
                failures.append(sample+": inconsistent geometry")
            if max(delta,extent)>1 or not min(row["solidPixels"]):
                differences.append([key,i,delta,extent,row["solidPixels"]])
    if report["issues"]!=differences or report["semanticsMissing"]!=missing:
        failures.append(sample+": inconsistent verdict")
    if missing:
        open_cases.append(f"{sample} image role and name ({missing})")
    open_cases.extend(f"{sample} {case}" for case in differences)

for engine in ("quickjs","v8"):
    sample = "presence-updates-"+engine
    updates = read(sample)
    verify_files(sample,updates["sources"])
    original = read("presence-badge-"+engine)
    if (updates["engine"]!=engine or set(updates["cases"])!=set(original["cases"])
            or updates["cliSha256"]!=original["cliSha256"]):
        failures.append(sample+": inconsistent baseline")
    differences = []
    for key,case in updates["cases"].items():
        if case["activations"]!=[["Rotate"]]*4 or len(case["captures"])!=5:
            failures.append(sample+": incomplete update sequence")
        for i,frame in enumerate(case["captures"]):
            if len(frame["image"])!=64 or frame["changedPixels"]<0:
                failures.append(sample+": invalid capture")
            if frame["changedPixels"]:
                differences.append([key,i,frame["changedPixels"]])
    if differences!=updates["issues"]:
        failures.append(sample+": inconsistent update results")
    open_cases.extend(f"{sample} {case}" for case in differences)

slot_web = read("presence-slot-react")
for engine in ("quickjs","v8"):
    sample = "presence-slot-"+engine
    report = read(sample)
    verify_files(sample,report["sources"])
    if (report["engine"]!=engine or report["version"]!=slot_web["version"] or report["version"]!="9.75.0"
            or set(report["cases"])!={"light-1","light-2","dark-1","dark-2"}):
        failures.append(sample+": incomplete matrix")
    differences = []
    for key,case in report["cases"].items():
        ref = slot_web["cases"][key]
        if len(ref["hashes"])!=5 or len(set(ref["hashes"]))!=1 or len(case["rows"])!=16 or not case["image"]:
            failures.append(sample+": incomplete capture "+key)
        for i,(row,web) in enumerate(zip(case["rows"],ref["rows"],strict=True)):
            matches = [n for n in presence_web["cases"][key]["rows"]
                       if (n["status"],n["outOfOffice"])==(web["status"],web["outOfOffice"])]
            if (len(matches)!=6 or any(n["color"]!=web["color"] for n in matches)
                    or row["expected"]!=list(map(int,web["color"][4:-1].split(",")))
                    or len(row["mismatched"])!=2 or web["path"]!="M0 0H20V20H0Z"):
                failures.append(sample+": inconsistent reference color")
            if any(row["mismatched"]):
                differences.append([key,i,row["mismatched"]])
    if differences!=report["issues"]:
        failures.append(sample+": inconsistent results")
    open_cases.extend(f"{sample} {case}" for case in differences)

divider_web = read("divider-react")
for engine in ("quickjs","v8"):
    sample = "divider-" + engine
    divider = read(sample)
    verify_files(sample,divider["sources"])
    if (divider["engine"]!=engine or divider["version"]!=divider_web["version"] or divider["version"]!="9.75.0"
            or set(divider["cases"])!={"light-1","light-2","dark-1","dark-2"}):
        failures.append(sample + ": incomplete matrix")
    missing = 0
    differences = []
    for key,case in divider["cases"].items():
        ref = divider_web["cases"][key]
        scale = int(key[-1])
        if (len(ref["hashes"])!=5 or len(set(ref["hashes"]))!=1 or len(case["rows"])!=16
                or len(case["styles"])!=12 or not case["image"]):
            failures.append(sample + ": incomplete capture " + key)
        if case["styleErrors"]:
            open_cases.append(sample + " " + key + " caption style")
        for i,(row,web) in enumerate(zip(case["rows"],ref["rows"],strict=True)):
            missing += row["orientation"]!=web["orientation"]
            if (row["role"].lower()!=web["role"] or bool(row["labelledBy"])!=web["labelled"]
                    or len(row["segments"])!=1+int(web["labelled"])
                    or (web["labelled"] and (row["text"]!=web["text"] or len(row["caption"])!=2))):
                failures.append(sample + ": inconsistent content " + key)
            stroke = list(map(int,web["stroke"][4:-1].split(",")))
            for j,segment in enumerate(row["segments"]):
                bounds = segment["bounds"]
                delta = max(abs(a-b) for a,b in zip(*bounds))/scale if all(bounds) else None
                if delta!=segment["error"]:
                    failures.append(sample + ": inconsistent stroke " + key)
                if delta is None or delta>1 or segment["colors"]!=[stroke]*2 or segment["thickness"]!=[scale]*2:
                    differences.append([key,i,"stroke",j])
            if row["edgeError"]>1:
                differences.append([key,i,"geometry"])
            if row["caption"] and max(abs(a-b) for a,b in zip(*row["caption"]))>scale:
                differences.append([key,i,"caption"])
    if differences!=divider["issues"] or missing!=divider["orientationMissing"]:
        failures.append(sample + ": inconsistent results")
    if missing:
        open_cases.append(f"{sample} orientation ({missing})")
    open_cases.extend(f"{sample} {case}" for case in differences)

badge_web = read("badge-react")
for engine in ("quickjs","v8"):
    sample = "badge-" + engine
    badge = read(sample)
    verify_files(sample, badge["sources"])
    if (badge["engine"] != engine or badge["version"] != "9.75.0" or badge_web["version"] != "9.75.0"
            or set(badge["cases"]) != {"light-1","light-2","dark-1","dark-2"}):
        failures.append(sample + ": incomplete matrix")
    differences = []
    for key, case in badge["cases"].items():
        ref = badge_web["cases"][key]
        if (len(ref["hashes"]) != 5 or len(set(ref["hashes"])) != 1 or len(case["rows"]) != 41
                or len(case["styles"]) != 40 or not case["image"]):
            failures.append(sample + ": invalid capture " + key)
        for i,(row,web) in enumerate(zip(case["rows"],ref["rows"],strict=True)):
            if (row["text"] != web["text"] or set(row["samples"]) != {"top","fill"}
                    or (row["mark"] is None)!=(web["mark"] is None)):
                failures.append(sample + ": content mismatch " + key)
            def badge_edges(box):
                return box["x"],box["y"],box["x"]+box["width"],box["y"]+box["height"]
            delta = max(abs(a-b) for a,b in zip(badge_edges(web),badge_edges(row["box"])))
            if row["mark"] and web["mark"]:
                delta = max(delta, *(abs(a-b) for a,b in zip(row["mark"],web["mark"],strict=True)))
            if delta!=row["edgeError"]:
                failures.append(sample + ": inconsistent geometry " + key)
            if max(delta,row["inkError"])>1 or any(a!=b for a,b in row["samples"].values()):
                differences.append([key,i,delta,row["inkError"],row["samples"]])
                open_cases.append(f"{sample} {key} case {i}")
    if differences != badge["issues"]:
        failures.append(sample + ": inconsistent differences")
badge_edges_report = read("badge-edges")
verify_files("badge-edges",badge_edges_report["sources"])
if set(badge_edges_report["cases"]) != {e+"-"+k for e in ("quickjs","v8") for k in badge_web["cases"]}:
    failures.append("Incomplete badge edge matrix")
edge_issues = []
for label, rows in badge_edges_report["cases"].items():
    engine,key = label.split("-",1)
    scale = int(key[-1])
    for i,(row,web) in enumerate(zip(rows,badge_web["cases"][key]["rows"],strict=True)):
        maximum = 0
        for y,a,b in row["changes"]:
            if not 0<=y<40*scale or a==b:
                failures.append("Invalid badge scanline "+label)
            maximum = max(maximum,240*scale if a is None or b is None else max(abs(x-z) for x,z in zip(a,b,strict=True)))
        if row["radius"] != web["radius"] or row["maximum"] != maximum/scale:
            failures.append("Invalid badge edge result "+label)
        if maximum>scale:
            edge_issues.append([engine,key,i,maximum/scale])
            open_cases.append(f"{label} badge profile {i}")
if edge_issues!=badge_edges_report["issues"]:
    failures.append("Invalid badge edge issue list")
counter_web = read("counter-badge-react")
for engine in ("quickjs","v8"):
    sample = "counter-badge-" + engine
    counter = read(sample)
    verify_files(sample, counter["sources"])
    if (counter["engine"] != engine or counter["version"] != "9.75.0" or counter_web["version"] != "9.75.0"
            or set(counter["cases"]) != {"light-1","light-2","dark-1","dark-2"}):
        failures.append(sample + ": incomplete matrix")
    differences = []
    for key, case in counter["cases"].items():
        ref = counter_web["cases"][key]
        if (len(ref["hashes"]) != 5 or len(set(ref["hashes"])) != 1 or len(case["rows"]) != 28
                or not case["styles"] or not case["image"]):
            failures.append(sample + ": invalid capture " + key)
        for i,(row,web) in enumerate(zip(case["rows"],ref["rows"],strict=True)):
            if web is None:
                if row is not None or i not in (0,20):
                    failures.append(sample + ": zero visibility " + key)
                continue
            if (row["mark"] is None) != (web["mark"] is None):
                failures.append(sample + ": missing icon " + key)
            elif row["mark"] is not None:
                error = max(abs(a-b) for a,b in zip(row["mark"], web["mark"], strict=True))
                if error > row["edgeError"]:
                    failures.append(sample + ": unreported icon displacement " + key)
            if row["text"] != web["text"] or len(row["samples"]) != (2 if web["background"].startswith("rgb(") else 0):
                failures.append(sample + ": content or sample missing " + key)
            if max(row["inkError"],row["edgeError"]) > 1 or row["samples"][:1] != row["samples"][1:]:
                differences.append([key,i,row["edgeError"],row["inkError"],row["samples"]])
                open_cases.append(f"{sample} {key} case {i}")
    if differences != counter["issues"]:
        failures.append(sample + ": inconsistent differences")
context = read("context")
verify_files("context",context["sources"])
for engine in ("quickjs","v8"):
    for scale in (1,2):
        for name,count in (("context/test",29),("RadioHome",5),("RadioEnd",5)):
            item = context["cases"][f"{name}-{engine}-{scale}"]
            changes = [e["args"] for e in item["events"] if e["name"]=="change"]
            if item["steps"]!=count or changes!=([["a"],["b"]] if name=="context/test" else []):
                failures.append("Invalid context replay "+name)
card_web = card_contract.reference()
card_pixels = read("card-pixels")
verify_files("card-pixels", card_pixels["sources"])
if set(card_pixels["cases"])!={e+"-"+k for e in ("quickjs","v8") for k in card_contract.STATES}:
    failures.append("Incomplete card pixel matrix")
for engine in ("quickjs","v8"):
    suite = "cards-"+engine
    cards = read(suite)
    verify_files(suite,cards["sources"])
    if (cards["engine"]!=engine or cards["version"]!=card_web["version"]
            or set(cards["cases"])!=card_contract.STATES):
        failures.append(suite+": incomplete Card matrix")
    differences = []
    for key, case in cards["cases"].items():
        ref = card_web["cases"][key]
        if not case["image"] or case["steps"]!=1+2*len(ref["trace"]):
            failures.append(suite+": incomplete Card input trace "+key)
        if case["actions"]!=ref["trace"][-1]["actions"]:
            differences.append([key,"actions",case["actions"]])
        for label,error in card_contract.geometry(ref,case["boxes"]).items():
            differences.append([key,label,error])
        if len(case["samples"])!=12:
            failures.append(suite+": missing Card samples "+key)
        for index,pair in enumerate(case["samples"]):
            if pair[0]!=pair[1]:
                box=index//3
                left,top,right,bottom=card_contract.edges(ref["boxes"]["cards"][box])
                x,y=[((left+right)/2,top),(left+6,(top+bottom)/2),((left+right)/2,bottom-1)][index%3]
                differences.append([key,box,x,y,pair])
        counts = card_pixels["cases"].get(engine+"-"+key, {})
        if (set(counts)!={"surface","content","preview","logo","outside"}
                or any(type(v)!=int or v<0 for v in counts.values())
                or sum(counts.values())!=case["changedPixels"]):
            failures.append(suite+": invalid pixel accounting "+key)
        if case["changedPixels"]:
            open_cases.append(suite+" "+key+" RGB differences "+str(case["changedPixels"]))
    if cards["issues"]!=differences:
        failures.append(suite+": Card ledger mismatch")
    if differences:
        open_cases.append(suite+": Card comparison failures "+str(len(differences)))

weights = read("font-weight-native")
weight_reference = read("font-weight-browser")
verify_files("font-weight",weights["sources"])
weight_issues=[]
if set(weights["cases"])!={f"{e}-{s}" for e in ("quickjs","v8") for s in (1,2)}:
    failures.append("Missing weight matrix")
for name, records in weights["cases"].items():
    case=weight_reference["cases"][name.split("-")[-1]]
    if len(case["hashes"])!=5 or len(set(case["hashes"]))!=1:
        failures.append("Unstable weight reference "+name)
    if [r["weight"] for r in records]!=[400,500,600,700]:
        failures.append("Incomplete font weights "+name)
    for record,ref in zip(records,case["rows"],strict=True):
        delta={k:record["layout"][k]-ref[k] for k in ("width","height","y")}
        if record["web"]!=ref or record["delta"]!=delta:
            failures.append("Incorrect font advance evidence "+name)
        if any(delta.values()):
            weight_issues.append([name,ref["weight"],delta])
            open_cases.append(f"{name} font weight {ref['weight']} {delta}")
if weight_issues!=weights["issues"]:
    failures.append("Inconsistent font weight ledger")

spin = read("spin-button-native")
spin_web = read("spin-button-react")
spin_pixels = read("spin-button-pixels")
spin_states = read("spin-states-native")
spin_reference = read("spin-states-react")
for suite, report in (("spin-button-native",spin),("spin-button-pixels",spin_pixels),
                      ("spin-states-native",spin_states)):
    verify_files(suite, report["sources"])
themes = {"light-1","light-2","dark-1","dark-2"}
variants = {t+"-"+state for t in themes for state in ("focus","hover","arrow","press")}
for reference, expected in ((spin_web,themes),(spin_reference,variants)):
    if reference["version"]!="9.75.0" or set(reference["cases"])!=expected:
        failures.append("Incomplete SpinButton browser matrix")
    for key, row in reference["cases"].items():
        if len(row["hashes"])!=5 or len(set(row["hashes"]))!=1:
            failures.append("Unstable SpinButton browser reference "+key)
for report, expected in ((spin,themes),(spin_pixels,themes),(spin_states,variants)):
    if set(report["cases"])!={engine+"-"+key for engine in ("quickjs","v8") for key in expected}:
        failures.append("Incomplete SpinButton engine matrix")
for name,case in spin["cases"].items():
    ref=spin_web["cases"][name.split("-",1)[1]]
    if case["values"]!=[item["value"] for item in ref["trace"]+ref["edits"]]:
        open_cases.append(name+" SpinButton value mismatch")
    if case["issues"]:
        open_cases.append(name+" SpinButton contract differences "+str(len(case["issues"])))
    regions=spin_pixels["cases"][name]["rgbDifferences"]
    if set(regions)!={"outside","border","corners","fill","editor","arrows"} or any(
            type(n)!=int or n<0 for n in regions.values()):
        failures.append(name+" invalid SpinButton pixel counts")
    if sum(regions.values()):
        open_cases.append(name+" SpinButton RGB differences "+str(sum(regions.values())))
state_issues=[]
for name,case in spin_states["cases"].items():
    fields={"top","left","bottom","inner","editor","button","buttonTop","right","focused","value"}
    if set(case["native"])!=fields or set(case["web"])!=fields:
        failures.append(name+" incomplete SpinButton state")
    for field,value in case["web"].items():
        if case["native"].get(field)!=value:
            state_issues.append([name,field,value,case["native"].get(field)])
    if case["diffBounds"] is not None:
        open_cases.append(name+" SpinButton nonidentical state image")
if state_issues!=spin_states["issues"]:
    failures.append("SpinButton state differences do not match recorded samples")
if state_issues:
    open_cases.append("SpinButton state sample mismatches "+str(len(state_issues)))

for probe in ("curved-stroke","check-stroke","round-fill"):
    verify_files(probe,read(probe)["sources"])
for engine in ("quickjs", "v8"):
    try:
        base = read("performance-geometry-" + engine)
        candidate = read("performance-candidate-" + engine)
        failures.extend(f"performance {engine}: {issue}" for issue in performance_issues(engine, base, candidate))
    except (KeyError, OSError, ValueError, TypeError) as error:
        failures.append(f"performance {engine}: {error}")
for msg in failures:
    print("INVALID", msg)
for msg in open_cases:
    print("OPEN", msg)
print(f"{len(failures)} invalid measurements or sources, {len(open_cases)} open checks.")
sys.exit(1 if failures else 2 if open_cases and "--require-parity" in sys.argv else 0)
