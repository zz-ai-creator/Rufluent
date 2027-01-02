"""Replay the public Rust gallery and retain views at navigation boundaries."""
import hashlib
import json
import ruvis_pin
from pathlib import Path
import subprocess
import sys
import tempfile
from PIL import Image

if not __debug__:
    raise RuntimeError("Assertions required")
def verify_files(nodes):
    def lookup(role, label):
        row, = [n for n in nodes if n["role"] == role and n["label"] == label]
        return row

    bookmarks = lookup("Tree", "Bookmarks")["layoutBounds"]
    index = lookup("Tree", "Project index")["layoutBounds"]
    assert bookmarks["x"] + bookmarks["width"] < index["x"]
    assert index["x"] + index["width"] <= 848 and index["y"] + index["height"] <= 608
    assert lookup("TreeItem", "Team folder")["expanded"] is False
    assert lookup("TreeItem", "Offline folder")["expanded"] is True
    bottom = index["y"]
    for label, level, position in [
        ("Design files", 1, 1), ("Color palette", 2, 1),
        ("Font samples", 2, 2), ("Release notes", 1, 2),
    ]:
        row = lookup("TreeItem", label)
        assert (row["level"], row["posInSet"], row["setSize"]) == (level, position, 2)
        assert row["focused"] == (label == "Design files")
        assert row["expanded"] is (True if label == "Design files" else None)
        box = row["layoutBounds"]
        assert box["x"] == index["x"] and box["width"] == index["width"]
        assert box["y"] >= bottom and box["height"] > 0
        bottom = box["y"] + box["height"]
    assert bottom <= index["y"] + index["height"]


cli, renderer = sys.argv[1:3]
options = sys.argv[3:]
if len(set(options)) != len(options) or set(options) - {"--matrix", "--regions"}:
    raise SystemExit("Optional flags: --matrix --regions")
batch = "--matrix" in options
regions = "--regions" in options
jobs = {}
out = Path(tempfile.mkdtemp(dir="target/rust", prefix="gallery-")).resolve()
print(out, flush=True)
scenario = json.loads(Path("apps/gallery/test.json").read_bytes())
views = {"09:00 Walk through the latest draft":"schedule-playing","Color palette":"flat-tree","Enter a review note":"note-empty","Note saved: Check contrast":"note-saved","More actions: Print, Export":"overflow","Share the agenda":"teaching","13:00 Review the accessibility findings":"schedule","Review by Ben and Ada":"reviewers","Travel plan":"bookmarks", "Budget pinned":"budget-pinned", "Meeting notes":"workspace-files", "Hue 211 / Saturation 59% / Brightness 100% / Opacity 99%":"color-mixer", "Calendar updated":"calendar-notice", "Folder Shared":"folders", "Viewing Draft reports":"projects", "Development":"delivery", "Gold #eaa300":"gold", "Example links":"navigation", "Ocean #0078d4":"accent", "Pick a color":"choices", "Denim label for Work":"denim", "Project routing":"lists", "Send to Operations":"routed", "Found AB":"search", "High contrast preview":"contrast", "Notifications":"messages", "Report preview":"overlay", "Report status":"drawer", "The report has unsaved changes.":"dialog", "Save a local copy":"tooltip", "Report actions":"popover", "Project cards":"cards", "Last action: Share":"cards-share", "Project checklist":"accordion", "Include the version number and a summary of changes.":"accordion-open", "Workspace tabs":"tabs", "Completed this month: 18":"tabs-selected", "Right-to-left navigation":"reverse", "Document path":"trail", "Waiting for notes":"spinner", "More counter actions":"submenu", "Counter commands":"menu", "Numeric input":"numbers", "Choose a format":"radios", "Field validation":"fields", "Show initials":"photo", "Show photo":"initials", "Pinned":"pinned", "Editing a value":"form", "Saved: AB":"saved", "Type scale":"type", "Activations: 2":"buttons", "Use Enter to add a line.":"info", "Lines: 2":"textarea"}
assert len(set(views.values())) == len(views), "Gallery screenshot names must be unique"
report = {}
for theme in ("light", "dark"):
    for scale in (1, 2):
        key = f"{theme}-{scale}"
        steps = []
        shots = {}
        for action in scenario:
            steps.append(action)
            if action.get("assertSemantics",{}).get("label") == "Ada Lovelace":
                steps.append({"inspect":"Ada Lovelace"})
            if action.get("assertSemantics",{}).get("label","").startswith("Grace Hopper "):
                steps.append({"inspect":action["assertSemantics"]["label"]})
                view = ("online","away","restored")[sum(k in shots for k in ("online","away","restored"))]
                shots[view] = out / f"{key}-{view}.png"
                if regions:
                    steps.append({"tree": True})
                steps.append({"screenshot":shots[view].as_posix()})
            visible = action.get("assertVisible")
            if isinstance(visible, dict) and visible.get("role") == "Menu":
                visible = {"Commands": "Counter commands", "More commands": "More counter actions",
                           "Related examples": "Example links"}.get(visible["label"])
            if action.get("inspect") == "Waiting for notes":
                visible = "Waiting for notes"
            if visible in ("Enter a review note", "Note saved: Check contrast"):
                steps.append({"inspect": "Back to schedule"})
            view = views.get(visible) if isinstance(visible, str) else None
            if view == "flat-tree" and not regions:
                steps.append({"tree": True})
            if view and view not in shots:
                if view in ("menu", "submenu", "folders"):
                    steps.append({"advanceMs": 400})
                shots[view] = out / f"{key}-{view}.png"
                if regions:
                    steps.append({"tree": True})
                steps.append({"screenshot":shots[view].as_posix()})
        assert len(shots) == len(views) + 3
        path = out / f"{key}.json"
        path.write_text(json.dumps(steps))
        jobs[key] = (theme, scale, path, steps, shots)

env = ruvis_pin.environment(renderer)
command = [cli, "test", "-p", "rufluent-gallery", "--engine", "native", *ruvis_pin.renderer_args(renderer)]
if batch:
    matrix = [{"id": key, "theme": t, "scale": d, "scenario": str(path)}
              for key, (t,d,path,_,_) in jobs.items()]
    file = out / "matrix.json"
    file.write_text(json.dumps(matrix, indent=2))
    result = subprocess.run([*command, "--matrix", str(file), "--json"], capture_output=True, env=env)
    (out / "matrix.trace.json").write_bytes(result.stdout)
    outcome = json.loads(result.stdout)
    assert "cases" in outcome, outcome.get("diagnostics")
    cases = outcome["cases"]
    assert [case["id"] for case in cases] == list(jobs)
    for case in cases:
        (out / (case["id"] + ".trace.json")).write_text(json.dumps(case["result"]))
    assert not result.returncode and all(case["exitCode"] == 0 for case in cases), out
    ruvis_pin.record_hosts(outcome, renderer, env, out / "ruvis-pin.json", out / "matrix.trace.json")

for key, (theme, scale, path, steps, shots) in jobs.items():
    trace = out / f"{key}.trace.json"
    if not batch:
        result = subprocess.run([*command, "--theme", theme, "--scale", str(scale),
                                 "--scenario", str(path), "--json"], capture_output=True, env=env)
        trace.write_bytes(result.stdout)
    data = json.loads(trace.read_bytes())
    assert not result.returncode and data["ok"], str(data["diagnostics"])[:500]
    if not batch:
        ruvis_pin.record_hosts(data, renderer, env, out / f"{key}.pin.json", trace)
    assert not data["requiresVm"] and data["behavior"] == "rust"
    assert len(data["steps"]) == len(steps) and all(step["ok"] for step in data["steps"])
    if regions:
        frames = {}
        for i, action in enumerate(steps):
            if "screenshot" not in action:
                continue
            tree = data["steps"][i - 1]
            assert i > 0 and tree["action"] == "tree" and tree["elements"]
            image_file = Path(action["screenshot"])
            frames[image_file.name] = dict(sha256=hashlib.sha256(image_file.read_bytes()).hexdigest(),
                                           nodes=tree["elements"])
        assert frames.keys() == {p.name for p in shots.values()}
        folders = frames[shots["folders"].name]["nodes"]
        for label in ("Project inbox", "Archived files", "Shared files"):
            item, = [n for n in folders if n["role"]=="Button" and n["label"]==label]
            assert item["bounds"] and item["layoutBounds"]
            for field in ("x", "y", "width", "height"):
                assert abs(item["bounds"][field]-item["layoutBounds"][field])<=1, (label, field)
        files = frames[shots["flat-tree"].name]["nodes"]
        (out / f"{key}.regions.json").write_text(json.dumps(frames), encoding="utf-8")
    else:
        files, = [s["elements"] for s in data["steps"] if s["action"] == "tree"]
    verify_files(files)
    notices = [s["announcement"] for s in data["steps"] if s["action"] == "announcement"]
    assert [(a["text"], a["assertive"]) for a in notices] == [
        ("Enter a review note", True), ("Note saved: Check contrast", False)]
    assert notices[1]["sequence"] == notices[0]["sequence"] + 1
    inspected = [s["semantics"] for s in data["steps"] if s["action"] == "inspect"]
    playback = [s for s in inspected if s["name"] == "Play sessions"]
    ids = [s["elementId"] for s in playback]
    assert len(ids) == 6 and all(ids) and len(set(ids[:5])) == 1 and ids[-1] != ids[0], ids
    assert [(s["role"], s["ariaPressed"], s["focused"]) for s in playback] == [
        ("Button", False, True), ("Button", True, True), ("Button", True, True),
        ("Button", False, True), ("Button", True, True), ("Button", False, False)]
    pages = [s for s in inspected if s["name"] in ("Show walkthrough", "Show accessibility", "Show decisions")]
    assert [(s["name"], s["selected"]) for s in pages] == [
        ("Show decisions", True), ("Show decisions", False), ("Show walkthrough", True),
        ("Show accessibility", True), ("Show walkthrough", True)]
    assert all(s["role"] == "Tab" and not s["focused"] for s in pages)
    # Oversized instructions can force the panel through the right gutter.
    returns = [s["layoutBounds"] for s in data["steps"]
               if s["action"] == "inspect" and s["label"] == "Back to schedule"]
    assert len(returns) == 2 and returns[0] == returns[1]
    for box in returns:
        assert box["x"] >= 220 and box["x"] + box["width"] <= 848, box
    queries = [s for s in inspected if s["role"] == "SearchBox" and s["name"] == "Find saved name"]
    assert [(s["value"], s["focused"]) for s in queries] == [("a", True), ("", True)]
    marks = [s for s in inspected if s["role"] == "Checkbox" and s["name"] == "Mark all files"]
    assert [s["checked"] for s in marks] == [True, "mixed", False, True, False]
    bar, = [s for s in inspected if s["role"] == "Toolbar" and s["name"] == "File commands"]
    assert bar["orientation"] == "horizontal"
    labels = [s for s in inspected if s["role"] == "Button" and s["name"] in ("In review", "Internal")]
    assert [(s["name"], s.get("ariaPressed")) for s in labels] == [
        ("In review", False), ("In review", True), ("Internal", None)]
    delivery = [s for s in inspected if s["role"] == "ColumnHeader" and s["name"] == "Team"]
    assert [s["ariaSort"] for s in delivery] == ["none", "ascending", "descending"]
    assert not any(s["focused"] for s in delivery)
    headers = [s for s in inspected if s["role"] == "ColumnHeader" and s["name"] == "File"]
    assert [s["ariaSort"] for s in headers] == ["ascending", "descending", "ascending"]
    cells = [s for s in data["steps"] if s["action"] == "inspect" and s["semantics"]["role"] == "Cell"]
    assert len(cells) == 6
    assert [a["layoutBounds"]["y"] < b["layoutBounds"]["y"] for a,b in zip(cells[::2],cells[1::2])] == [True, False, True]
    # MessageBarTitle::after supplies one trailing space in the referenced AX name (tools/messages.py).
    uploaded, = [s for s in inspected if s["role"] == "Group" and s["name"] == "Uploaded "]
    assert uploaded["labelledBy"] and not uploaded["accessibilityHidden"]
    file_view, = [s for s in inspected if s["role"] == "Toolbar" and s["name"] == "File view"]
    assert file_view["orientation"] == "horizontal"
    density, = [s for s in inspected if s["role"] == "RadioGroup" and s["name"] == "Row density"]
    assert not density["accessibilityHidden"]
    radios = [s for s in inspected if s["role"] == "Radio" and s["name"] in ("Compact", "Comfortable")]
    assert [(s["name"], s["checked"], s["focused"]) for s in radios] == [
        ("Compact", True, True), ("Comfortable", False, True),
        ("Comfortable", True, True), ("Compact", False, False),
        ("Compact", True, True), ("Comfortable", False, False)]
    toggles = [s for s in data["steps"] if s["action"] == "inspect" and s["label"] == "Show labels"]
    assert [(s["semantics"]["role"], s["semantics"]["ariaPressed"], s["semantics"]["focused"])
            for s in toggles] == [("Button", True, True), ("Button", False, True), ("Button", True, True)]
    pins = [s for s in data["steps"] if s["action"] == "inspect" and s["label"] == "Pin budget"]
    assert [(s["semantics"]["role"], s["semantics"]["ariaPressed"]) for s in pins] == [
        ("Button", checked) for checked in (False, True, False, True, False)
    ]
    assert all(s["semantics"]["focused"] for s in pins[:4])
    assert all(s["layoutBounds"] == pins[0]["layoutBounds"] for s in pins)
    box = toggles[0]["layoutBounds"]
    assert all(s["layoutBounds"] == box for s in toggles)
    assert box["x"] + box["width"] <= 848 and box["y"] + box["height"] <= 640
    recent = [s for s in data["steps"] if s["action"] == "inspect" and s["label"] == "Recent files"]
    assert all(s["semantics"]["role"] == "Table" and not s["semantics"]["focused"]
               and not s["semantics"]["accessibilityHidden"] for s in recent)
    compact, comfortable, restored, uploaded_table = [s["layoutBounds"] for s in recent]
    assert compact == restored == uploaded_table
    assert comfortable == dict(compact, height=compact["height"] + 20)
    navigation, = [s for s in inspected if s["name"] == "Report navigation"]
    assert navigation["role"] == "Navigation" and not navigation["accessibilityHidden"]
    timeline = [s for s in inspected if s["name"] == "Timeline"]
    assert [s["selected"] for s in timeline] == [False, True]
    assert all(s["role"] == "Tab" and s["focused"] for s in timeline)
    month, = [s for s in inspected if s["name"] == "Month"]
    assert month["role"] == "Tab" and month["selected"] and not month["focused"]
    archive = [s for s in inspected if s["name"] == "Collections"]
    assert len(archive) == 1 and archive[0]["role"] == "Link" and archive[0]["focused"]
    location, current = [s for s in inspected if s["name"] in ("Document location", "Report")]
    assert location["role"] == "Navigation"
    assert current["role"] == "Button" and current["focused"] and current["current"] == "page" and current["disabled"]
    brief, = (s for s in inspected if s["name"] == "Launch brief")
    assert brief["role"] == "Group" and not brief["focused"]
    release, = (s for s in inspected if s["name"] == "Release notes")
    assert release["role"] == "Button" and release["expanded"] and release["focused"]
    placeholders = [s for s in inspected if s["name"] == "Loading note summary"]
    assert len(placeholders) == 2 and all(s["role"] == "ProgressBar" and s["busy"] is True
                                          and not s["focused"] for s in placeholders)
    waiting = [s for s in inspected if s["name"] == "Waiting for notes"]
    assert len(waiting) == 2 and all(s["role"] == "ProgressBar" and s["labelledBy"]
                                     and all(s.get(k) is None for k in ("valueMin", "valueMax", "valueNow"))
                                     and not s["focused"] for s in waiting)
    team = [s for s in inspected if s["name"] == "Review team size"]
    assert len(team) == 7
    assert all(s["role"] == "SpinButton" and s["valueMin"] == 3 and s["valueMax"] == 7
               and s["description"] == "Choose 3 to 7 people, or leave this pending."
               and s["valueText"] is None and s["value"] == s["accessibleValueText"] for s in team)
    assert [s["focused"] for s in team] == [True] * 6 + [False]
    # Escape restores the display. The last raw edit remains until the first step.
    assert [(s["value"], s["ariaValueNow"], s["valueNow"], s["accessibleValueNow"]) for s in team] == [
        ("Pending", None, None, None), ("6", "6", 6, 6), ("Pending", "6", 6, 6),
        ("4", "4", 4, 4), ("7", "7", 7, 7), ("3", "3", 3, 3), ("3", "3", 3, 3)]
    progress = [s for s in inspected if s["name"] == "Line goal"]
    assert [(s["role"], s["valueMin"], s["valueMax"], s["valueNow"]) for s in progress] == [
        ("ProgressBar", 0, 4, 2), ("ProgressBar", 0, 4, 0)]
    notes = [s for s in inspected if s["name"] in ("Notes", "Preview")]
    assert [(s["name"], s["value"], s["readOnly"]) for s in notes] == [
        ("Preview", "A\nB", True), ("Notes", "A\nB", False),
        ("Notes", "", False), ("Preview", "", True)]
    assert all(s["multiline"] for s in notes)
    projects = [s for s in inspected if s["name"] == "Project"]
    assert all(s["required"] and not s["multiline"] for s in projects)
    error = "Enter a project name Use a short name"
    hint = "Use a short name"
    assert [(s["value"], s["invalid"], s["description"]) for s in projects] == [
        ("", True, error), ("Atlas", False, hint), ("Atlas", False, hint), ("", True, error)]
    summaries = [s for s in inspected if s["name"] == "Summary"]
    assert [s["value"] for s in summaries] == ["Plan", "Plan", ""]
    assert all(s["multiline"] and not s["required"] and s["description"] == "Optional"
               for s in summaries)
    report[key] = {}
    for view, path in shots.items():
        with Image.open(path) as image:
            assert image.size == (880 * scale, 640 * scale)
        report[key][view] = hashlib.sha256(path.read_bytes()).hexdigest()
    avatars = [s for s in data["steps"] if s["action"]=="inspect" and s["label"]=="Ada Lovelace"]
    assert len(avatars)==3 and all(s["semantics"]["role"]=="Image" for s in avatars)
    box = avatars[0]["layoutBounds"]
    assert all(s["layoutBounds"]==box for s in avatars)
    x,y,w,h = [round(box[k]*scale) for k in ("x","y","width","height")]
    assert w==h==32*scale
    portraits = []
    for view in ("type","photo","initials"):
        with Image.open(shots[view]) as image:
            portraits.append(image.convert("RGB").crop((x,y,x+w,y+h)))
    before, photo, restored = portraits
    assert before.tobytes()==restored.tobytes()!=photo.tobytes()
    # Cover crops the 64x24 source to its center green and red bands.
    assert photo.getpixel((w//4,h//2))==(16,124,16)
    assert photo.getpixel((3*w//4,h//2))==(209,52,56)
    # A page-level card rule must not pad the track or expose a neighboring slide.
    backgrounds = {"schedule": (0, 107, 95), "schedule-playing": (0, 90, 158)}
    for view, fill in backgrounds.items():
        with Image.open(shots[view]) as image:
            slide = image.convert("RGB")
            crop = slide.crop((276*scale, 148*scale, 696*scale, 292*scale))
            colors = {rgb for _, rgb in crop.getcolors(300000)}
            assert not colors.intersection((set(backgrounds.values()) | {(92, 46, 145)}) - {fill})
            for x in (277, 694):
                assert slide.getpixel((x*scale, 220*scale)) == fill
    statuses = [s for s in data["steps"] if s["action"] == "inspect" and s["label"].startswith("Grace Hopper ")]
    assert len(statuses) == 3
    assert all(s["layoutBounds"] == statuses[0]["layoutBounds"] for s in statuses)
    x,y,w,h = [round(statuses[0]["layoutBounds"][k]*scale) for k in ("x","y","width","height")]
    assert w == h == 32*scale and 0 <= x <= 880*scale-w and 0 <= y <= 640*scale-h
    faces = []
    for view in ("online","away","restored"):
        with Image.open(shots[view]) as image:
            faces.append(image.convert("RGB").crop((x,y,x+w,y+h)).tobytes())
    assert faces[0] == faces[2] != faces[1]
    assert len({report[key][v] for v in views.values()}) == len(views)
    (out / "report.json").write_text(json.dumps(report, indent=2))
    print(key, len(steps), flush=True)
