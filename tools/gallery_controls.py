"""Compare Gallery controls with a shared React sheet. Reuse full PNGs at native resolution."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import sys
from html import escape
from urllib.parse import quote
import tempfile

from PIL import Image, ImageChops

if not __debug__:
    raise RuntimeError("Enable assertions")
roles = {"Button":"button", "TextInput":"textbox", "SearchBox":"searchbox", "Select":"combobox", "ComboBox":"combobox",
         "EditableComboBox":"combobox", "ListBox":"listbox"}
controls = {
    "lists":"list", "routed":"list", "reviewers":"picker", "form":"empty search",
    "saved":"saved search", "search":"saved search", "fields":"project summary contact",
    "info":"notes preview", "spinner":"notes preview", "textarea":"notes preview",
    "note-empty":"note", "note-saved":"filled", "radios":"encoding",
    "choices":"category color", "denim":"work color", "gold":"work color",
    "accent":"work color", "navigation":"work color",
}


buttons = {
    "type":"show status", "photo":"initial otherStatus", "initials":"show status",
    "online":"show status", "away":"show status", "restored":"show status",
    "trail":"resize", "reverse":"resize", "drawer":"export done", "overlay":"finish",
    "messages":"theme", "color-mixer":"resetColor",
    "form":"saveName resetName", "saved":"saveName resetName", "search":"saveName resetName",
    "spinner":"clear", "textarea":"clear", "info":"clear", "fields":"clearFields",
}
for view in ("buttons", "menu", "submenu", "pinned"):
    buttons[view] = "secondary outline subtle transparent disabled"
for view in ("cards", "cards-share", "tooltip", "popover"):
    buttons[view] = "view share details"
for view in ("schedule", "schedule-playing", "overflow"):
    buttons[view] = "review"
button_names = set(" ".join(buttons.values()).split())
row_cells = (button_names - {"clear", "clearFields", "resetColor"}) | {"contrast", "summary"}
button_focus = {"overlay":"overlay", "photo":"initial", "initials":"show", "online":"show", "away":"status",
                "restored":"status", "buttons":"outline", "saved":"saveName", "cards-share":"share"}
groups = {
    "tabs": ("rest", "views period"), "tabs-selected": ("tabs", "views period"),
    "accordion": ("rest", "checklist"), "accordion-open": ("open", "checklist"),
    "workspace-files": ("files", "files bookmarks flat"),
    "bookmarks": ("bookmarks", "files bookmarks flat"),
    "flat-tree": ("flat", "files bookmarks flat"),
}


panels = {"numbers":"hours limit pending", "budget-pinned":"budget", "calendar-notice":"calendar",
          "contrast":"contrast", "delivery":"delivery", "dialog":"dialog", "projects":"projects",
          "folders":"folders", "teaching":"teaching"}



def read(file):
    return json.loads(file.read_bytes())


def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


# SHA-256 of the sorted, LF-joined mode/view/cell keys of the 484-region review.
# Independent of input ordering, pixel scores and the current control selectors.
REGION_KEYS = {
    "controls": "13e35734e91e6c2872a06b64dcc16b6216d30bec10dc4c9950bdc0578374db2c",
    "groups": "888e416bbb9c5670db7ce38d5ca2b288c422f76ea190c6c00f1dbedc06c9a5c3",
    "panels": "5221d45fd8a148796ef38c894e2832bd6c4ee701179c039856879e83cda76873",
}


def validate_inventory(suite, rows, labels):
    if hashlib.sha256("\n".join(sorted(rows)).encode()).hexdigest() != REGION_KEYS[suite]:
        raise ValueError(f"Changed {suite} region list")
    if sorted(labels) != sorted(rows):
        raise ValueError(f"Missing or duplicated {suite} comparison panels")
    for key, row in rows.items():
        if "crop size" in row["issues"]:
            continue
        pixels, over, peak, flat = (row[k] for k in ("pixels", "over8", "peak", "flatPeak"))
        if not (0 <= over <= pixels and pixels > 0 and 0 <= flat <= peak <= 255
                and (over > 0) == (peak > 8)
                and ("pixels" in row["issues"]) == (over * 100 > pixels)
                and ("flat" in row["issues"]) == (flat > 1)):
            raise ValueError(f"Inconsistent pixel results for {key}")


def rect(node):
    return [node["layoutBounds"][f] for f in ("x","y","width","height")]


def edges(box):
    x,y,w,h = box
    return [x,y,x+w,y+h]


def validate_reference(state, groups):
    if not groups and state.get("layout") != "gallery-rows-v1":
        raise ValueError("Legacy phase-calibrated sheet is diagnostic only. Capture the natural React rows.")


def check_row(result, cell, nodes, target):
    if result["cell"] not in row_cells:
        return
    web = cell["row"]
    if not web or len(web) != 4 or min(web[2:]) <= 0:
        raise ValueError("Missing React row geometry")
    # Flat native traces have no parent IDs. Use the closest preceding enclosing
    # block wider than the control, skipping same-size action wrappers. Never
    # select the rectangle whose dimensions happen to fit the reference.
    l,t,r,b = edges(result["native"])
    for node in reversed(nodes[:nodes.index(target)]):
        if node["type"] != "div" or not node["layoutBounds"]:
            continue
        native = rect(node)
        x,y,right,bottom = edges(native)
        if x <= l and y <= t and r <= right and b <= bottom and right-x > r-l:
            break
    else:
        result["issues"].append("missing native row")
        return

    def geometry(box, row):
        x,y,w,h = row
        # Rows share the Gallery's horizontal origin and size. Vertical order
        # differs between sheets, so measure y within the row on both sides.
        return [x,x+w,h,box[0],box[0]+box[2],*edges([box[0]-x,box[1]-y,*box[2:]])]

    error = max(abs(a-b) for a,b in zip(geometry(result["native"],native), geometry(cell["box"],web)))
    result.update(nativeRow=native, webRow=web, rowEdgeError=error, edgeError=max(result["edgeError"],error))
    if error > 1:
        result["issues"].append("row geometry")


def crop(image, box, scale):
    l,t,r,b = edges(box)
    bounds = tuple(round(n*scale) for n in (l-4,t-4,r+4,b+4))
    assert 0 <= bounds[0] < bounds[2] <= image.width and 0 <= bounds[1] < bounds[3] <= image.height
    return image.crop(bounds).convert("RGB")


def crop_pair_key(native, browser):
    """Identify identical ordered RGB crops, including unequal-size comparisons."""
    def key(image):
        if image.mode != "RGB":
            raise ValueError("Expected RGB crops")
        return f"{image.width}x{image.height}:" + hashlib.sha256(image.tobytes()).hexdigest()

    return key(native) + "/" + key(browser)


def compare(view, name, state, nodes, native, browser, scale):
    cell = state["cells"][name]
    valid_roles = {"Button"} if name in button_names else roles.keys() - {"Button"}
    target, = [n for n in nodes if n["role"] in valid_roles and n["label"] == cell["label"]]
    x,y,w,h = cell["box"]
    dx,dy = cell["editor"][0]-x,cell["editor"][1]-y
    actual = rect(target)
    if name in button_names or name in ("list","encoding"):
        box = actual
    else:
        candidates = [rect(n) for n in nodes[:nodes.index(target)] if n["type"] in ("div","span") and n["layoutBounds"]]
        box = next(q for q in reversed(candidates) if abs(q[0]+dx-actual[0])<=1 and abs(q[1]+dy-actual[1])<=1)
    issues = []
    if name in ("list","picker"):
        items = [n for n in nodes if n["role"] == "Option" and n["layoutBounds"] and
                 box[1] <= rect(n)[1] < box[1]+box[3]]
        for (_,_,raw),opt in zip(cell["options"],items):
            nx,ny,nw,nh = rect(opt)
            if max(abs(q-r) for q,r in zip(edges([nx-box[0],ny-box[1],nw,nh]),
                                             edges([raw[0]-x,raw[1]-y,*raw[2:]]))) > 1:
                issues.append("option geometry")
    if [roles[target["role"]],cell["label"]] not in state["ax"]: issues.append("role/name")
    if target["focused"] != cell["focused"]: issues.append("focus")
    if name in button_names:
        assert cell["focused"] == (name == button_focus.get(view))
        assert cell["disabled"] == (name == "disabled")
        if target["disabled"] != cell["disabled"]: issues.append("disabled")
    elif name != "list":
        expected = cell["text"] if name in ("work","category") else cell["value"]
        if name == "encoding": expected = "Use default encoding" if expected == "" else expected
        if target["value"] != expected: issues.append("value")
    if cell["font"] != ["14px","600" if name in button_names else "400","20px"]: issues.append("browser font")
    if name in ("list","picker"):
        if [n["label"] for n in items] != [q[0] for q in cell["options"]]: issues.append("options")
        if name == "list" and [n["selected"] for n in items] != [q[1]=="true" for q in cell["options"]]:
            issues.append("selected")
    element = [actual[0]-box[0],actual[1]-box[1],*actual[2:]]
    error = max(abs(a-b) for a,b in zip([*box[2:],*edges(element)],
                                        [w,h,*edges([dx,dy,*cell["editor"][2:]])]))
    if error>1: issues.append("geometry")
    result = pixels_for(view, name, state, cell, box, error, issues, native, browser, scale)
    check_row(result, cell, nodes, target)
    return result


def compare_group(view, name, state, nodes, native, browser, scale):
    cell = state["cells"][name]
    role = "Tab" if name in ("views","period") else "Button" if name=="checklist" else "TreeItem"
    if role=="Button":
        headers = [n for n in nodes if n["role"]=="Button" and n["layoutBounds"]
                   and n["label"] in ("Scope","Review pending","Release notes")]
        assert len(headers)==3
        first = min(headers,key=lambda n:rect(n)[1])
        x,y = rect(first)[:2]
        bottom = max(rect(n)[1]+rect(n)[3] for n in headers)
        root = next(n for n in reversed(nodes[:nodes.index(first)]) if n["type"]=="div"
                    and n["layoutBounds"] and rect(n)[:2]==[x,y] and y+rect(n)[3]>=bottom)
    else:
        kind = "TabList" if role=="Tab" else "Tree"
        root, = [n for n in nodes if n["role"]==kind and n["label"]==cell["label"]]
    box = rect(root)
    x,y,w,h = box
    wx,wy,ww,wh = cell["box"]
    items = [n for n in nodes if n["role"]==role and n["layoutBounds"]
             and x<=rect(n)[0]<x+w and y<=rect(n)[1]<y+h]
    items.sort(key=lambda n:(rect(n)[1],rect(n)[0]))
    issues = []
    if role!="Button" and [kind.lower(),root["label"]] not in state["ax"]:
        issues.append("group role/name")
    if len(items)!=len(cell["items"]):
        issues.append("item count")
    error = max(abs(w-ww),abs(h-wh))
    for i,(n,r) in enumerate(zip(items,cell["items"])):
        nx,ny,nw,nh = rect(n)
        rx,ry,rw,rh = r["box"]
        error = max(error, *(abs(a-b) for a,b in zip(edges([nx-x,ny-y,nw,nh]),edges([rx-wx,ry-wy,rw,rh]))))
        if r["ax"] != [role.lower(), n["label"]]:
            issues.append(f"item {i} role/name")
        for attr in ("disabled","selected","expanded","focused"):
            expected = r["focus" if attr=="focused" else attr]
            if attr in ("selected","expanded") and expected is not None:
                expected = {"true":True,"false":False}[expected]
            if n[attr]!=expected:
                issues.append(f"item {i} {attr}")
    if error>1:
        issues.append("geometry")
    result = pixels_for(view, name, state, cell, box, error, issues, native, browser, scale)
    result["items"] = [n["label"] for n in items]
    return result


def compare_panel(view, name, state, nodes, native, browser, scale):
    cell = state["cells"][name]
    wx,wy,ww,wh = cell["box"]
    def one(role, label):
        found, = [n for n in nodes if n["layoutBounds"] and n["role"]==role and n["label"]==label]
        return found

    def container(anchor):
        x,y,w,h = rect(anchor)
        return next(n for n in reversed(nodes[:nodes.index(anchor)]) if n["type"]=="div"
                    and n["layoutBounds"] and rect(n)[0]<=x and rect(n)[1]<=y
                    and rect(n)[2]>w and rect(n)[3]>=h)

    if name=="projects":
        root = one("Navigation","Project pages")
    elif name=="delivery":
        root = one("Grid","Deliveries")
    elif name=="teaching":
        root = one("Dialog","Review guide")
    elif name=="calendar":
        root = one("ListItem","Calendar updated")
    elif name=="contrast":
        root = one("Button","Switch theme")
    elif name in ("hours","limit","pending"):
        root = container(one("SpinButton",cell["items"][0]["text"]))
    elif name=="budget":
        root = container(container(one("Button","Undo pin")))
    else:
        root = container(one("Button","Cancel" if name=="dialog" else "Project inbox"))
    box = rect(root)
    x,y,w,h = box
    roles = {"Checkbox","GridCell","ColumnHeader"} if name=="delivery" else {"SpinButton","Button","Tab"}
    nodes_in_box = [n for n in nodes if n["role"] in roles and n["layoutBounds"]
                    and x<=rect(n)[0]<x+w and y<=rect(n)[1]<y+h]
    if name=="teaching":
        # The overlay covers other controls without unmounting them.
        nodes_in_box = [n for n in nodes_in_box if nodes.index(n)>nodes.index(root)]
    issues = []
    error = max(abs(w-ww),abs(h-wh))
    if len(nodes_in_box)!=len(cell["items"]):
        issues.append("count")
    for r in cell["items"]:
        label = r["text"]
        if not label:
            # The selection gridcell takes its name from the checkbox.
            label = next(c["text"] for c in cell["items"] if c["checked"] is not None
                         and c["box"][1]==r["box"][1])
        candidates = [n for n in nodes_in_box if n["label"]==label and
                      (n["role"]=="Checkbox")== (r["checked"] is not None)]
        if len(candidates)!=1:
            issues.append(label+" role/name")
            continue
        n, = candidates
        if [n["role"].lower(),label] not in state["ax"]:
            issues.append(label+" AX")
        if not n["bounds"] or any(abs(n["bounds"][k]-n["layoutBounds"][k])>1 for k in ("x","y","width","height")):
            issues.append(label+" transform")
        nx,ny,nw,nh = rect(n)
        rx,ry,rw,rh = r["box"]
        error = max(error, *(abs(a-b) for a,b in zip(edges([nx-x,ny-y,nw,nh]),edges([rx-wx,ry-wy,rw,rh]))))
        for attr,key in (("focused","focus"),("disabled","disabled"),("ariaSort","sort"),("checked","checked"),
                         ("expanded","expanded"),("current","current")):
            expected = r[key]
            if attr=="expanded" and expected is not None:
                expected = expected=="true"
            if n[attr]!=expected:
                issues.append(label+" "+attr)
        if n["role"]=="SpinButton" and n["value"]!=r["value"]:
            issues.append(label+" value")
    if error>1:
        issues.append("geometry")
    result = pixels_for(view, name, state, cell, box, error, issues, native, browser, scale)
    check_row(result, cell, nodes, root)
    result["items"] = [n["label"] for n in nodes_in_box]
    return result


def pixels_for(view, name, state, cell, box, error, issues, native, browser, scale):
    result = dict(view=view,cell=name,native=box,web=cell["box"],state=state["id"],
                  browserFont=cell.get("font"),edgeError=error,issues=issues)
    a,b = crop(browser,cell["box"],scale),crop(native,box,scale)
    if a.size != b.size:
        issues.append("crop size")
        return result
    r,g,blue = ImageChops.difference(a,b).split()
    diff = ImageChops.lighter(ImageChops.lighter(r,g),blue)
    pixels = diff.width*diff.height
    count = sum(diff.histogram()[9:])
    if count*100>pixels: issues.append("pixels")
    # Probe the middle of the straight top and bottom edges and the interior padding.
    left = 4*scale
    top = 4*scale
    bottom = diff.height-4*scale-1
    probes = [(diff.width//2,top),(diff.width//2,bottom),(left+3*scale,top+6*scale)]
    flat = max(diff.getpixel(pt) for pt in probes)
    if flat > 1: issues.append("flat")
    result.update(flatPeak=flat,pixels=pixels,over8=count,peak=diff.getextrema()[1],bounds=diff.getbbox())
    return result


def panel(path, box, scale, caption, out):
    l,t,r,b = edges(box)
    x,y,right,bottom = [round(n*scale) for n in (l-4,t-4,r+4,b+4)]
    url = escape(quote(Path(os.path.relpath(path, out)).as_posix()))
    return (f'<figure><figcaption>{caption}</figcaption><div style="width:{right-x}px;height:{bottom-y}px">'
            f'<a href="{url}"><img loading="lazy" src="{url}" alt="{caption}" '
            f'style="left:{-x}px;top:{-y}px"></a></div></figure>')


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("gallery", type=Path)
    args.add_argument("reference", type=Path)
    sheets = args.add_mutually_exclusive_group()
    sheets.add_argument("--groups", action="store_true", help="Check the React tab, accordion and tree sheet")
    sheets.add_argument("--actions", action="store_true", help="Include the companion React button sheet")
    sheets.add_argument("--panels", action="store_true", help="Check Gallery panels, navigation and overlays")
    opts = args.parse_args()
    out = Path(tempfile.mkdtemp(dir="target/rust", prefix="gallery-controls-")).resolve()
    print(out, flush=True)
    plan = controls.copy()
    if opts.actions:
        for view, names in buttons.items():
            plan[view] = (plan.get(view, "")+" "+names).strip()
    elif opts.groups:
        plan = {view:names for view, (_,names) in groups.items()}
    elif opts.panels:
        plan = panels

    html = ["""<!doctype html><html lang="en"><meta charset="utf-8"><title>Gallery controls</title>
    <style>body{font:15px system-ui;margin:24px;background:#edf2f6;color:#172940}
    article{padding:16px;background:white;border-radius:8px;margin-bottom:12px;overflow:auto}
    figure{margin:8px 0}div{overflow:hidden;position:relative}img{position:absolute}
    figcaption{color:#45637b;padding:4px 0}.failed{border-left:5px solid #bc371e}h2{font-size:16px}
    </style><h1>Gallery controls</h1><p>CSS margin 4 px. Select a crop to open the source frame.</p>
    <p>Natural Gallery rows report horizontal position and row-relative edges. Vertical packing is independent.</p>
    <label><input type="checkbox" onchange="document.querySelectorAll('.passed').forEach(a=>a.hidden=this.checked)"> Only differences outside limits</label>"""]
    report = {}
    failed_pairs = {}
    for key in ("light-1","light-2","dark-1","dark-2"):
        scale = int(key[-1])
        frames = read(opts.gallery / (key+".regions.json"))
        shots = read(opts.gallery / "report.json")[key]
        cache = {}
        for view,names in plan.items():
            path = opts.gallery / f"{key}-{view}.png"
            frame = frames[path.name]
            assert digest(path) == frame["sha256"] == shots[view]
            with Image.open(path) as image:
                assert image.size == (880*scale,640*scale)
                for name in names.split():
                    mode = view if view in ("routed","reviewers","textarea","search","denim") else "rest"
                    if name=="color" and view in ("gold","accent","navigation"): mode="closed"
                    if name in button_names:
                        mode = button_focus.get(view, "actions")
                    if opts.groups:
                        mode = groups[view][0]
                    if opts.panels:
                        mode = "rest" if view in ("numbers","budget-pinned","calendar-notice") else view
                    if mode not in cache:
                        sample = opts.reference / f"{key}-{mode}.png"
                        state = read(sample.with_suffix(".json"))
                        validate_reference(state, opts.groups)
                        assert (state["key"],state["id"],state["scale"],state["version"]) == (key,mode,scale,"9.75.0")
                        assert state["hashes"] == [digest(sample)]*5
                        with Image.open(sample) as im:
                            assert im.size == ((1080*scale,1120*scale) if opts.panels else (600*scale,800*scale) if opts.groups else (880*scale,1200*scale))
                            cache[mode] = state,im.convert("RGB")
                    web,sheet = cache[mode]
                    label = f"{key}/{view}/{name}"
                    row = (compare_panel if opts.panels else compare_group if opts.groups else compare)(view,name,web,frame["nodes"],image,sheet,scale)
                    report[label] = row
                    if row["issues"]:
                        failed_pairs[label] = crop_pair_key(crop(image, row["native"], scale),
                                                            crop(sheet, row["web"], scale))
                    status = ", ".join(row["issues"]) or "OK"
                    category = "failed" if row["issues"] else "passed"
                    html.append(f'<article class="{category}"><h2>{label} · {status}</h2>'
                                f'Edge error {row["edgeError"]:.3f} CSS px · over 8: {row.get("over8","n/a")} '
                                f'· peak: {row.get("peak","n/a")} · flat probes: {row.get("flatPeak","n/a")}')
                    html.append(panel(opts.reference / f"{key}-{mode}.png", row["web"], scale, "React", out))
                    html.append(panel(path, row["native"], scale, "Rufluent", out)+"</article>")
        assert len(cache)==(6 if opts.groups else 15 if opts.actions else 7)
    (out/"index.html").write_text("\n".join(html),encoding="utf8")
    (out/"report.json").write_text(json.dumps(report,indent=2))
    failed = [k for k,r in report.items() if r["issues"]]
    print(len(report),len(failed),failed[:10])
    (out / "failed-pairs.json").write_text(json.dumps(failed_pairs, indent=2), encoding="utf8")
    return int(bool(failed))


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (AssertionError, ValueError, KeyError, OSError) as exc:
        # gallery_review treats exit 1 as a completed report with differences.
        print(f"Gallery comparison incomplete ({type(exc).__name__}): {exc}", file=sys.stderr)
        raise SystemExit(2)
