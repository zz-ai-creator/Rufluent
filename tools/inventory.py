"""Index declarations, not inferred runtime compatibility."""
import hashlib
import json
import re
from pathlib import Path

old = Path("legacy/slint")
catalog = Path("catalog")
react = json.loads((catalog / "react-v9.json").read_text(encoding="utf8"))
assert react["version"] == "9.75.0"
links = {}
for row in (old / "catalog/coverage.md").read_text(encoding="utf8").splitlines():
    if row.startswith("| ") and row.count("|") == 5:
        key, _, _, impl = map(str.strip, row[1:-1].split("|"))
        links[key] = impl

exports = {}
for root in ("base", "tokens", "icons"):
    for path in sorted((old / root).rglob("*.slint")):
        text = re.sub(r"//[^\n]*", "", path.read_text(encoding="utf8"))
        declarations = list(re.finditer(r"\bexport\s+(component|global|enum|struct)\s+([\w-]+)", text))
        for index, match in enumerate(declarations):
            end = declarations[index+1].start() if index+1 < len(declarations) else len(text)
            block = text[match.end():end]
            key = path.relative_to(old).as_posix() + "#" + match[2]
            exports[key] = dict(kind=match[1], declarations=re.findall(
                r"(?m)^[ \t]*((?:(?:in|out|in-out)\s+property\s*<[^>]+>\s*[\w-]+|(?:pure\s+)?callback\s+[\w-]+(?:\([^)]*\))?))", block))

pilots = {
    "Button": ("button", ["click"], ["children", "icon"], ["activation", "focus-visible"]),
    "Input": ("textbox", ["change"], ["contentBefore", "contentAfter"], ["editing", "composition", "undo"]),
    "Select": ("combobox", ["change"], ["children", "icon"], ["native options", "dismiss", "focus return"])
}
implementations = {
    "Button": dict(props=["label", "ariaLabel", "disabled", "size", "appearance", "shape", "iconPosition"], events=["pressed"], slots=["default","icon"]),
    "Input": dict(props=["ariaLabel","placeholder","readOnly","disabled","size","invalid","appearance"], model="string", slots=["contentBefore","contentAfter"]),
    "Select": dict(props=["ariaLabel","disabled","size","invalid","appearance"], model="string", events=["change"], slots=["icon"], choices=["Auto","Manual"])
}
def contract_axes(properties):
    # Only top-level literal choices. Slot HTML types contain unrelated nested unions.
    axes = {}
    for key, spec in properties.items():
        text = spec["type"]
        if text == "ButtonSize | undefined":
            axes[key] = ["small", "medium", "large"]
        elif re.fullmatch(r'"[^"]+"(?: \| "[^"]+")*(?: \| undefined)?', text):
            axes[key] = re.findall(r'"([^"]+)"', text)
        elif text in ("boolean", "boolean | undefined"):
            axes[key] = [False, True]
    return axes


def reference_contract(component):
    props = component["properties"]
    return dict(role=component["role"], axes=contract_axes(props),
                required=sorted(k for k,v in props.items() if v["required"]),
                callbacks=sorted(k for k,v in props.items() if re.match(r"on[A-Z]",k) and "=>" in v["type"]),
                slots=sorted(k for k,v in props.items() if "WithSlotShorthandValue" in v["type"] or (component["name"]=="Input" and k=="input")
                             or (k=="children" and v["type"]!="undefined")))


rows = {}
for c in react["components"]:
    key = c["name"]
    props = sorted(c["properties"])
    role, events, slots, needs = pilots.get(key, (None, [], [], []))
    pilot = key in pilots
    repro = {"Button":"examples/button/App.ruvue","Input":"examples/editor/App.ruvue",
             "Select":"examples/popup/App.ruvue"}.get(key)
    rows[key] = dict(export=key, package=c["source"], referenceContract=reference_contract(c), legacy=links[key], migration="unverified",
        variants={"default":dict(parity="open" if pilot else "unassessed",
        contract=dict(candidateProps=props, events=events, slots=slots, role=role),
        states=["rest","hover","press","focus","disabled"] if pilot else [],
        capabilities=needs, owner="Rufluent", blocker="remaining capabilities" if pilot else "unassessed",
        implementation=implementations.get(key), reproduction=repro,
        evidence=["catalog/pilot.json","catalog/pilot-2x.json"] if pilot else [])})
for key in pilots:
    for locale in ("cjk","rtl"):
        rows[key]["variants"][locale] = dict(parity="open",
            reproduction=f"examples/locales/{locale.upper()}.ruvue",
            reference="catalog/react-variants.json", evidence="catalog/locales.json")
for variant, case in {"small":"smallPlain", "large":"largePlain", "constrained":"constrained"}.items():
    rows["Button"]["variants"][variant] = dict(parity="open", fixture=case,
        reference="catalog/react-variants.json", reproduction="examples/sizes/App.ruvue")
for position in ("before","after"):
    rows["Button"]["variants"]["icon-"+position] = dict(parity="open",
        reference="tools/reference/icons.jsx", reproduction="examples/icons/App.ruvue",
        evidence="catalog/button-icons.json")
for case in ("primary", "secondary", "outline", "subtle", "transparent", "square", "circular"):
    rows["Button"]["variants"][case] = dict(parity="open",
        reference="tools/reference/appearances.jsx", reproduction="examples/appearances/App.ruvue",
        evidence="catalog/button-appearances.json")
for key in ("Input","Select"):
    for appearance in ("outline","underline","filled-darker","filled-lighter"):
        rows[key]["variants"][appearance] = dict(parity="open", reference="tools/reference/fields.jsx",
            reproduction="examples/appearances/Fields.ruvue", evidence="catalog/field-appearances.json")
    for variant, case in {"small":"smallPlain","large":"largePlain","invalid":"invalid"}.items():
        rows[key]["variants"][variant] = dict(parity="open", fixture=case,
            reference="catalog/react-variants.json", reproduction="examples/sizes/Fields.ruvue",
            evidence="catalog/field-sizes.json")
rows["Label"]["migration"] = "partial"
rows["Label"]["variants"]["default"].update(
    parity="open", implementation=dict(props=["size","weight","required","disabled"], slots=["default","required"]),
    reproduction="examples/label/App.ruvue", blocker="direct htmlFor prop and accessible naming",
    evidence=["catalog/labels-quickjs.json","catalog/labels-v8.json"])
foundation_reports = ["catalog/foundations-quickjs.json","catalog/foundations-v8.json"]
for key,props,gaps in [
    ("Text",["size","weight"],"decoration, fonts, truncation and wrapping"),
    ("Badge",[],"size, color, appearance, shape and icons"),
    ("Divider",[],"vertical, content, alignment and separator semantics"),
    ("Avatar",["initials","shape","size"],"name, presence, image, palette and accessibility")]:
    rows[key]["migration"] = "partial"
    rows[key]["variants"]["default"].update(parity="open",blocker=gaps,
        implementation=dict(props=props,slots=["default"] if key in ("Text","Badge") else []),
        reproduction="examples/foundations/App.ruvue",evidence=foundation_reports)
rows["Switch"]["migration"] = "partial"
rows["Switch"]["variants"]["default"].update(
    parity="open", implementation=dict(props=["label","disabled","size"],model="boolean"),
    reproduction="examples/probes/switch/App.ruvue", blocker="disabledFocusable, label positions and external focus outline",
    evidence=["catalog/switch-quickjs.json","catalog/switch-v8.json"])
for key,model,gaps in (("Checkbox","boolean","explicit required overrides and custom indicators"),
                       ("Radio","string","group validation, accessible descriptions")):
    rows[key]["migration"] = "partial"
    rows[key]["variants"]["default"].update(
        parity="open",implementation=dict(props=["label","disabled"]+(["value"] if key=="Radio" else ["id","shape","size","labelPosition","required","ariaDescribedBy"]),
                                           model=model,events=["change"]),
        reproduction="examples/choices/App.ruvue",blocker=gaps,
        evidence=["catalog/choices-quickjs.json","catalog/choices-v8.json"])
check = rows["Checkbox"]["variants"]["default"]
check["evidence"].extend([f"catalog/field-links-{engine}.json" for engine in ("quickjs","v8")])
check["implementation"]["namedModels"] = {"mixed":"boolean"}
check["evidence"].extend([f"catalog/checkbox-{mode}-{engine}.json"
                          for mode in ("binary","mixed") for engine in ("quickjs","v8")])
rows["Field"]["migration"] = "partial"
rows["Field"]["variants"]["default"].update(
    parity="open", implementation=dict(props=["controlId","label","size","orientation","required","hint",
        "validationMessage","validationState"],slots=["default","validationMessageIcon"]),
    reproduction="examples/field/App.ruvue", blocker="automatic Input binding and alert role",
    evidence=["catalog/field-quickjs.json","catalog/field-v8.json","catalog/field-links-quickjs.json","catalog/field-links-v8.json"])
rows["ProgressBar"]["migration"] = "partial"
rows["ProgressBar"]["variants"]["default"].update(
    parity="open",implementation=dict(props=["ariaLabel","value","max","shape","thickness","color"]),
    reproduction="examples/progress/App.ruvue",blocker="transitions and indeterminate motion",
    evidence=["catalog/progress-quickjs.json","catalog/progress-v8.json"])
rows["RadioGroup"]["migration"] = "partial"
rows["RadioGroup"]["variants"]["default"].update(
    parity="open",implementation=dict(props=["layout","ariaLabel"],slots=["default"],model="string",events=["change"]),
    reproduction="examples/radio-group/App.ruvue",blocker="Home and End behavior, required and disabled group state",
    evidence=["catalog/radio-group-quickjs.json","catalog/radio-group-v8.json","catalog/inline-widths.json"])
rows["Radio"]["variants"]["default"]["implementation"]["props"].append("labelPosition")
for token in json.loads((catalog/"themes.json").read_text(encoding="utf8"))["typography"]:
    key = token[0].upper()+token[1:]
    rows[key]["migration"] = "partial"
    rows[key]["variants"]["default"].update(
        parity="open",implementation=dict(props=["align","wrap","block"],slots=["default"],token=token),
        reproduction="examples/typography/App.ruvue",blocker="decorations, truncation, bidirectional alignment and wrapping variants",
        evidence=["catalog/typography-quickjs.json","catalog/typography-v8.json"])
for key,props in (("Tab",["value","label","ariaLabel","disabled","reserveSelectedTabSpace"]),
                  ("TabList",["vertical","size","ariaLabel"])):
    rows[key]["migration"] = "partial"
    implementation = dict(props=props,slots=["default"])
    if key=="Tab":
        implementation.update(slots=["icon"])
    else:
        implementation.update(model="string",events=["tabSelect"])
    rows[key]["variants"]["default"].update(
        parity="open",implementation=implementation,reproduction="examples/tabs/App.ruvue",
        blocker="appearances, disabled list state and overflow",
        evidence=["catalog/tabs-quickjs.json","catalog/tabs-v8.json"])
for key,props in (("Breadcrumb",["rtl"]),("BreadcrumbItem",[]),("BreadcrumbDivider",["rtl","size"]),
                  ("BreadcrumbButton",["label","ariaLabel","current","disabled","size"])):
    rows[key]["migration"] = "partial"
    impl = dict(props=props,slots=[] if key=="BreadcrumbDivider" else ["default"])
    if key=="BreadcrumbButton":
        impl.update(events=["pressed"],slots=["default","icon"])
    rows[key]["variants"]["default"].update(
        parity="open",implementation=impl,reproduction="examples/breadcrumb/App.ruvue",
        blocker="navigation and current page semantics, arrow focus mode",
        evidence=["catalog/breadcrumb-quickjs.json","catalog/breadcrumb-v8.json"])
for key,props in (("Accordion",["collapsible","multiple"]),("AccordionItem",["value","disabled","panelId"]),
                  ("AccordionHeader",["label","size","expandIconPosition"]),("AccordionPanel",[])):
    rows[key]["migration"] = "partial"
    impl = dict(props=props,slots=["default"])
    if key=="Accordion":
        impl.update(model="string[]",events=["toggle"])
    if key=="AccordionHeader":
        impl.update(slots=["default","icon","expandIcon"])
    rows[key]["variants"]["default"].update(
        parity="open",implementation=impl,reproduction="examples/accordion/App.ruvue",
        blocker="reduced motion, easing curves and heading levels",
        evidence=[f"catalog/{name}-{engine}.json" for name in ("accordion","accordion-multiple")
                  for engine in ("quickjs","v8")])
for key in ("Menu","MenuTrigger","MenuList","MenuPopover","MenuItem"):
    rows[key]["migration"] = "partial"
    impl = dict(props=[],slots=["default"])
    if key=="Menu":
        impl.update(model="boolean",events=["openChange"])
    if key=="MenuTrigger":
        impl.update(props=["label","id","disabled"])
    if key=="MenuList":
        impl.update(props=["checkedName"],namedModels={"checkedItems":"string[]"},events=["checkedValueChange"])
    if key=="MenuItem":
        impl.update(props=["label","disabled"],slots=["default","icon"],events=["activate"])
    rows[key]["variants"]["default"].update(
        parity="open",implementation=impl,reproduction="examples/menu/App.ruvue",
        blocker="intrinsic popover sizing, trigger composition and nested focus painting",
        evidence=["catalog/menu-quickjs.json","catalog/menu-v8.json"] + [f"catalog/menu-{mode}-{engine}.json" for mode in ("local","controlled","locked","nested") for engine in ("quickjs","v8")])
for key in ("MenuGroup","MenuGroupHeader","MenuDivider"):
    rows[key]["migration"] = "partial"
    rows[key]["variants"]["default"].update(
        parity="open",implementation=dict(props=[],slots=[] if key=="MenuDivider" else ["default"]),
        reproduction="examples/menu-groups/App.ruvue",
        blocker="group labelling and presentation role",
        evidence=["catalog/groups-quickjs.json","catalog/groups-v8.json"])
for key in ("MenuItemCheckbox","MenuItemRadio","MenuItemSwitch"):
    rows[key]["migration"] = "partial"
    rows[key]["variants"]["default"].update(
        parity="open",implementation=dict(props=["label","name","value","disabled"],slots=["default"],events=["activate"]),
        reproduction="examples/menu-choices/App.ruvue",
        blocker="controlled checkedValues across multiple groups and custom indicators",
        evidence=["catalog/menu-choices-quickjs.json","catalog/menu-choices-v8.json"])
assert len(rows) == len(react["components"])
def digest(path):
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
requirements = {
    "Button": dict(required=["pointer capture","keyboard activation","visible focus"],
                   observed="Release inside activates once across the movement matrix",
                   remaining=["disabledFocusable"], evidence="catalog/events-quickjs.json"),
    "Input": dict(required=["selection","model forwarding","read-only","placeholder"],
                  observed="One update:modelValue per committed edit in the keyboard fixture",
                  remaining=["desktop IME composition","bidirectional selection"],
                  localeEvidence="catalog/locales.json", interactionEvidence="catalog/editor.json",
                  modelProbe="examples/updates/App.ruvue", modelEvidence="catalog/contracts-quickjs.json"),
    "Select": dict(required=["combobox role","accessible value","options","keyboard navigation","dismiss"],
                   observed="Escape and Tab commit the pending choice and close the anchored popup",
                   remaining=["general option model","platform accessibility"],
                   keyboardEvidence="catalog/select-keys.json", popupEvidence="catalog/popup.json",
                   instanceTest="examples/instances/test.json")
}
data = dict(primitives={"Icon":dict(migration="partial",slots=["default"],evidence=foundation_reports,
    reproduction="examples/foundations/App.ruvue",blocker="glyph coverage and accessible naming")},requirements=requirements, reference=react["package"], version=react["version"], components=rows,
    legacyExports=exports, themes=list(json.loads((catalog/"themes.json").read_text())["themes"]),
    icons={p.as_posix():digest(p) for p in sorted(Path("crates/rufluent/icons").rglob("*.svg"))},
    rights=["LICENSE","crates/rufluent/icons/LICENSE.txt",*[p.as_posix() for p in sorted(Path("licenses").glob("*.txt"))]])
(catalog/"inventory.json").write_text(json.dumps(data, indent=2, ensure_ascii=False)+"\n", encoding="utf8", newline="\n")
print(len(rows),len(exports),len(data["icons"]))
