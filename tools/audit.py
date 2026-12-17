"""Check pilot evidence integrity separately from the full parity decision."""
import json
from pathlib import Path
import sys

from check_pilot import regressions
from performance_checks import issues as performance_issues
from evidence import digest
from lifetime import dynamic_issues
from keyboard import matches, scenarios

catalog = Path("catalog")
failures = []
open_cases = []
reports = {}


def read(name):
    return json.loads((catalog / (name + ".json")).read_text(encoding="utf8"))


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
             "field-appearances", "field-ink", "theme-pilots", "locales", "contracts-quickjs","contracts-v8", "select-keys", "select-tab", "css-paint", "css-border", "events-quickjs"):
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
for control, cases in matrix.items():
    name = f"keyboard-{control}-quickjs"
    keyboard = read(name)
    verify_files(name,keyboard["sources"])
    if (set(keyboard["cases"]) != set(cases) or keyboard["version"] != "9.75.0"
            or keyboard["engine"] != "quickjs"):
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
events = reports["events-quickjs"]
actions = json.loads(Path("examples/events/actions.json").read_text(encoding="utf8"))
if set(events["cases"]) != set(actions) or len(events["movement"]) != 6:
    failures.append("events-quickjs: incomplete action matrix")
for item in events["movement"]:
    native = ["Save"] if item["nativeActivated"] else []
    if item["browser"]["events"] != native:
        open_cases.append(f"pointer movement: {item['browser']['dx']}px, return={item['browser']['back']}")
for case, result in events["cases"].items():
    if [step["action"] for step in result["react"]] != actions.get(case) or set(result["checks"])!={"value","events"}:
        failures.append(f"events-quickjs: incomplete {case}")
    for field, failure in result["checks"].items():
        if failure:
            open_cases.append(f"events-quickjs: {case} {field}: {failure}")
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
context = read("context")
verify_files("context",context["sources"])
for engine in ("quickjs","v8"):
    for scale in (1,2):
        for name,count in (("context/test",29),("RadioHome",5),("RadioEnd",5)):
            item = context["cases"][f"{name}-{engine}-{scale}"]
            changes = [e["args"] for e in item["events"] if e["name"]=="change"]
            if item["steps"]!=count or changes!=([["a"],["b"]] if name=="context/test" else []):
                failures.append("Invalid context replay "+name)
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
