"""Index declarations, not inferred runtime compatibility."""
import hashlib
import json
import re
from pathlib import Path

catalog = Path("catalog")
react = json.loads((catalog / "react-v9.json").read_text(encoding="utf8"))
assert react["version"] == "9.75.0"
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
    rows[key] = dict(export=key, package=c["source"], referenceContract=reference_contract(c), migration="unverified",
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
    parity="open", implementation=dict(props=["size","weight","required","disabled","htmlFor","ariaLabel"], slots=["default","required"]),
    reproduction="examples/label/App.ruvue", blocker="Named label activation, automatic slot naming and exact raster comparison",
    evidence=["catalog/labels-quickjs.json","catalog/labels-v8.json","catalog/label-association-react.json","catalog/label-association-quickjs.json","catalog/label-association-v8.json"])
foundation_reports = ["catalog/foundations-quickjs.json","catalog/foundations-v8.json"]
for key,props,gaps in [
    ("Text",["size","weight"],"decoration, fonts, truncation and wrapping"),
    ("Badge",["size","color","appearance","shape","iconPosition"],"forced colors, font-relative icons and tiny glyph samples"),
    ("Divider",["alignContent","appearance","inset","vertical"],"orientation semantics, caption style inspection and RTL"),
    ("Avatar",["image","name","initials","shape","size","color","idForColor","rtl"],"presence, image, custom icons, status, edge samples and accessibility")]:
    rows[key]["migration"] = "partial"
    rows[key]["variants"]["default"].update(parity="open",blocker=gaps,
        implementation=dict(props=props,slots={"Divider":["default"],"Badge":["default","icon"],"Text":["default"]}.get(key,[])),
        reproduction="examples/foundations/App.ruvue",evidence=foundation_reports)
rows["Image"]["migration"] = "partial"
rows["Image"]["variants"]["default"].update(
    parity="open", blocker="Image interpolation, shadows, broken-image rendering and intrinsic sizing",
    implementation=dict(props=["src","alt","width","height","fit","block","shape","bordered","shadow"],slots=[]),
    reproduction="examples/images/src/App.ruvue",evidence=["catalog/images-react.json","catalog/images-quickjs.json","catalog/images-v8.json","catalog/image-origins.json"])
rows["Avatar"]["variants"]["default"].update(
    reproduction="examples/avatar/App.ruvue",
    evidence=foundation_reports+["catalog/avatar-react.json","catalog/avatar-quickjs.json","catalog/avatar-v8.json","catalog/avatar-edges.json","catalog/avatar-icon-react.json","catalog/avatar-icon-quickjs.json","catalog/avatar-icon-v8.json"])
rows["Divider"]["variants"]["default"].update(
    reproduction="examples/divider/App.ruvue",
    evidence=foundation_reports+["catalog/divider-react.json","catalog/divider-quickjs.json","catalog/divider-v8.json"])
rows["Badge"]["variants"]["default"].update(
    reproduction="examples/badge/App.ruvue",
    evidence=foundation_reports+["catalog/badge-edges.json","catalog/badge-react.json","catalog/badge-quickjs.json","catalog/badge-v8.json"])
rows["PresenceBadge"]["migration"] = "partial"
rows["PresenceBadge"]["variants"]["default"].update(
    parity="open", blocker="image role, accessible name, forced colors and subpixel-only colors",
    implementation=dict(props=["status","size","outOfOffice"],slots=["icon"]),
    reproduction="examples/presence-badge/App.ruvue",
    evidence=["catalog/presence-badge-react.json","catalog/presence-badge-quickjs.json","catalog/presence-badge-v8.json",
              "catalog/presence-slot-react.json","catalog/presence-slot-quickjs.json","catalog/presence-slot-v8.json",
              "catalog/presence-updates-quickjs.json","catalog/presence-updates-v8.json"])
rows["CounterBadge"]["migration"] = "partial"
rows["CounterBadge"]["variants"]["default"].update(
    parity="open", blocker="tiny glyph samples, font-relative icons and forced colors",
    implementation=dict(props=["count","overflowCount","showZero","dot","size","shape","appearance","color","iconPosition"],slots=["default","icon"]),
    reproduction="examples/counter-badge/App.ruvue",
    evidence=["catalog/counter-badge-react.json","catalog/counter-badge-quickjs.json","catalog/counter-badge-v8.json"])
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
rows["ToggleButton"]["migration"] = "partial"
rows["ToggleButton"]["variants"]["default"].update(
    parity="open",reproduction="examples/toggle/App.ruvue",
    implementation=dict(props=["label","ariaLabel","defaultChecked","isAccessible","disabled","size","appearance","shape","iconPosition"],
                        model="checked: boolean",slots=["default","icon"],events=["pressed","update:checked"]),
    blocker="Persistent aria-pressed semantics, disabledFocusable and raster differences",
    evidence=[f"catalog/toggle-{source}.json" for source in ("react","quickjs","v8")])
rows["CompoundButton"]["migration"] = "partial"
rows["CompoundButton"]["variants"]["default"].update(
    parity="open",reproduction="examples/compound/App.ruvue",
    implementation=dict(props=["label","secondaryContent","ariaLabel","disabled","size","appearance","shape","iconPosition"],
                        slots=["default","secondaryContent","icon"],events=["pressed"]),
    blocker="Pointer focus modality, exact raster, disabledFocusable and icon-only layout",
    evidence=[f"catalog/compound-{source}.json" for source in ("react","quickjs","v8")])
rows["SplitButton"]["migration"] = "partial"
rows["SplitButton"]["variants"]["default"].update(
    parity="open",reproduction="examples/split-button/App.ruvue",
    implementation=dict(props=["label","menuLabel","ariaLabel","expanded","disabled","size","appearance","shape","iconPosition"],
                        slots=["default","icon","menuIcon","menu"],events=["pressed","menuPressed"]),
    blocker="Exact raster comparison, custom action slots, disabled focus and high contrast",
    evidence=[f"catalog/split-button-{source}.json" for source in ("react","quickjs","v8")])
rows["MenuButton"]["migration"] = "partial"
rows["MenuButton"]["variants"]["default"].update(
    parity="open",reproduction="examples/menu-button/App.ruvue",
    implementation=dict(props=["label","ariaLabel","expanded","disabled","size","appearance","shape","iconPosition"],
                        slots=["default","icon","menuIcon"],events=["pressed"]),
    blocker="Exact raster comparison, icon-only variants, high contrast and custom trigger composition",
    evidence=[f"catalog/menu-button-{source}.json" for source in ("react","quickjs","v8")])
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
for key in ("Dialog","DialogTrigger","DialogSurface","DialogBody","DialogTitle","DialogContent","DialogActions"):
    impl = dict(props=[],slots=["default"])
    if key=="Dialog":
        impl.update(model="boolean",events=["openChange"])
    elif key=="DialogTrigger":
        impl.update(props=["label","appearance","action","disabled"],slots=[])
    rows[key]["migration"]="partial"
    rows[key]["variants"]["default"].update(
        parity="open",implementation=impl,reproduction="examples/dialog/App.ruvue",
        blocker="intrinsic modal viewport, dialog naming, trigger composition, non-modal and alert behavior",
        evidence=["catalog/dialog-react.json","catalog/dialog-quickjs.json","catalog/dialog-v8.json"])
for key in ("Drawer","DrawerHeader","DrawerHeaderTitle","DrawerBody","DrawerFooter","OverlayDrawer","InlineDrawer"):
    impl = dict(props=[],slots=["default"])
    if key in ("Drawer","OverlayDrawer","InlineDrawer"):
        impl["props"]=["position","size"]
        if key!="OverlayDrawer":
            impl["props"].append("separator")
        if key=="Drawer":
            impl["props"].append("type")
        if key=="OverlayDrawer":
            impl["events"]=["openChange"]
    if key=="DrawerHeaderTitle":
        impl["slots"].append("action")
    rows[key]["migration"]="partial"
    rows[key]["variants"]["default"].update(
        parity="open",implementation=impl,reproduction="examples/drawer/App.ruvue",
        blocker="automatic viewport, lazy mounting, modal semantics, focus restoration and motion",
        evidence=["catalog/drawer-react.json","catalog/drawer-quickjs.json","catalog/drawer-v8.json"])
for key in ("Popover","PopoverTrigger","PopoverSurface"):
    impl=dict(props=[],slots=["default"])
    if key=="Popover":
        impl.update(props=["size","appearance"],model="boolean",events=["openChange"])
    if key=="PopoverTrigger":
        impl.update(props=["label","disabled"],slots=[])
    rows[key]["migration"]="partial"
    rows[key]["variants"]["default"].update(
        parity="open",implementation=impl,reproduction="examples/popover/App.ruvue",
        blocker="initial focus, above-center placement, arrows, focus trap and automatic sizing",
        evidence=["catalog/popover-react.json","catalog/popover-quickjs.json","catalog/popover-v8.json"])
assert len(rows) == len(react["components"])
def digest(path):
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
for key, props, slots, gap in [
    ("Card", ["appearance","size","orientation"], ["default","floatingAction"],
     "selection, focus modes, interactive states and preview bleed"),
    ("CardHeader", [], ["image","header","description","action"],
     "header ID propagation, grid sizing for tall images and forced colors"),
    ("CardFooter", [], ["default","action"], "forced colors and RTL alignment"),
    ("CardPreview", [], ["default","logo"], "automatic child sizing and card edge placement")]:
    rows[key]["migration"]="partial"
    rows[key]["variants"]["default"].update(
        parity="open", implementation=dict(props=props,slots=slots),
        reproduction="examples/cards/App.ruvue",blocker=gap,
        evidence=["catalog/cards-react.json","catalog/cards-quickjs.json","catalog/cards-v8.json"])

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
    themes=list(json.loads((catalog/"themes.json").read_text())["themes"]),
    icons={p.as_posix():digest(p) for p in sorted(Path("crates/rufluent/icons").rglob("*.svg"))},
    rights=["LICENSE","crates/rufluent/icons/LICENSE.txt",*[p.as_posix() for p in sorted(Path("licenses").glob("*.txt"))]])
data["rufluentExports"] = {name[1:]:name for name in re.findall(
    r"default as (R\w+)", Path("crates/rufluent/src/index.ts").read_text(encoding="utf8"))}
for original, public in data["rufluentExports"].items():
    if original in rows:
        rows[original]["rufluentExport"] = public
    elif original in data["primitives"]:
        data["primitives"][original]["rufluentExport"] = public
(catalog/"inventory.json").write_text(json.dumps(data, indent=2, ensure_ascii=False)+"\n", encoding="utf8", newline="\n")
print(len(rows),len(data["icons"]))
