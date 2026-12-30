"""Check three editable multiselect fields in one native capture per theme and scale."""
from pathlib import Path
import json
from visual_matrix import VisualMatrix, digest


def capture(matrix):
    plan = Path(__file__).with_name("reference") / "combobox_multiple.json"
    actions = json.loads(plan.read_bytes())
    for theme in ("light", "dark"):
        for scale in (1, 2):
            key = f"{theme}-{scale}"
            steps = []
            for i, action in enumerate(actions):
                if isinstance(action, list):
                    steps.append({"pointerMove": action})
                elif action == "pick":
                    steps.extend({edge: actions[i-1]} for edge in ("pointerDown", "pointerUp"))
                elif action.startswith("text:"):
                    steps.extend({"key": ch} for ch in action[5:])
                elif i:
                    steps.append({"key": action})
                steps.extend([{"advanceMs": 32}, {"tree": True},
                              {"screenshot": (matrix.root / f"{key}-{i}.png").as_posix()}])
            matrix.add(key, theme, scale, steps, "reduce")
    return matrix.run(source="examples/comboboxes/src/Multiple.rv")


from PIL import Image, ImageChops
from gallery_pixels import regions


def pixels(matrix, key, i, scale, state):
    name = f"{key}-{i}.png"
    root = matrix.args.reference
    shot = root / name
    hashes = state["hashes"]
    if hashes != [digest(shot)] * 5:
        raise ValueError(f"Unstable or changed reference for {name}")
    zones = matrix.regions(shot, scale, root/f"{key}.json", f"/states/{i}/hashes")
    with Image.open(shot) as a, Image.open(matrix.root/name) as b:
        assert a.size == b.size == (848*scale, 312*scale)
        red, green, blue = ImageChops.difference(a.convert("RGB"), b.convert("RGB")).split()
    diff = ImageChops.lighter(ImageChops.lighter(red, green), blue)
    zones.append(dict(name="viewport", box=[0, 0, 848, 312], probes=[[4, 4]]))
    for label, rect in state["boxes"].items():
        x, y, w, h = box(rect)
        zone = dict(name=label, box=[x, y, w, h])
        if label.endswith("/editor") or label == "After" or label.count("/") == 1 and w > 220:
            zone["probes"] = [[x+w-12, y+h/2]]
        zones.append(zone)
    return regions(matrix.pairs[-1], diff)


def box(rect):
    return [rect[k] for k in ("x", "y", "width", "height")]


def edges(rect):
    x, y, w, h = box(rect)
    return x, y, x+w, y+h


def check_reference(matrix):
    directory = Path(__file__).with_name("reference")
    sources = {ext: digest(directory / ("combobox_multiple."+ext)) for ext in ("cjs","jsx","json")}
    actions = json.loads((directory/"combobox_multiple.json").read_bytes())
    root = matrix.args.reference
    frames = root / "frames"
    attempts = {}
    for line in (frames/"attempts.jsonl").read_bytes().splitlines():
        row = json.loads(line)
        attempts.setdefault(row["sample"], []).append(row)
    reports = {}
    all_hashes = set()
    for job in matrix.jobs:
        key = job["id"]
        path = root / f"{key}.json"
        doc = json.loads(path.read_bytes())
        assert doc["version"] == "9.75.0" and doc["sources"] == sources
        signature = [doc["browser"], doc["bundle"]]
        assert matrix.report.setdefault("browserAndBundle", signature) == signature
        assert [s["action"] for s in doc["states"]] == actions
        matrix.report.setdefault("reference", {})[key] = digest(path)
        for i, state in enumerate(doc["states"]):
            samples = attempts.pop(f"{key}-{i}.png")
            for j, row in enumerate(samples):
                assert row["scale"] == job["scale"] and len(row["hashes"]) == 5
                assert (len(set(row["hashes"])) == 1) == (j == len(samples)-1)
                all_hashes.update(row["hashes"])
            assert samples[-1]["hashes"] == state["hashes"]
        reports[key] = doc["states"]
    assert not attempts
    for sha in all_hashes:
        assert digest(frames/(sha+".png")) == sha
    matrix.report["samples"] = digest(frames/"attempts.jsonl")
    return reports

def compare(matrix, key, scale, result, states):
    report = matrix.report
    trees = [step["elements"] for step in result["steps"] if step["action"] == "tree"]
    assert len(trees) == len(states)
    summary = report["cases"][key] = dict(steps=len(result["steps"]), frames=[], boxes=0, maxEdge=0)
    for i, (state, nodes) in enumerate(zip(states, trees, strict=True)):
        def check(field, got, expected):
            if got != expected:
                report["issues"].append([key, i, field, got, expected])

        names = {}
        def by_role(role, axis="y"):
            return sorted((n for n in nodes if n["role"] == role), key=lambda n:n["layoutBounds"][axis])

        def buttons(label):
            return [n for n in by_role("Button") if n["label"] == label]

        boxes = state["boxes"]
        history = [n for n in nodes if (n["label"] or "").startswith("History ")]
        check("history", [n["label"] for n in history], [state["history"]])
        if len(history) == 1:
            names["History"] = history[0]
        combos = by_role("EditableComboBox", "x")
        check("fields", [n["label"] for n in combos], [c["name"] for c in state["combos"]])
        for role in ("Button", "Menu", "MenuItemCheckbox", "EditableComboBox", "ListBox", "Option"):
            actual = by_role(role, "x" if role=="EditableComboBox" else "y")
            web = [n for n in state["ax"] if n["role"] == role.removeprefix("Editable").lower()]
            if role in ("Button", "EditableComboBox"):
                actual.sort(key=lambda n:n["label"] or "")
                web.sort(key=lambda n:n["name"])
                check(role+" expanded", [n["expanded"] for n in actual], [n["attrs"].get("expanded") for n in web])
            check(role+" names", [n["label"] or "" for n in actual], [n["name"] for n in web])
            for field in ("focused", "disabled"):
                check(role+" "+field, [n[field] for n in actual], [n["attrs"].get(field,False) for n in web])
            if role == "MenuItemCheckbox":
                check("checked", [n["checked"] for n in actual], [n["attrs"]["checked"]=="true" for n in web])
        check("After focus", [n["focused"] for n in buttons("After")], [state["afterFocused"]])
        if len(buttons("After")) == 1:
            names["After"] = buttons("After")[0]
        for combo, expected in zip(combos, state["combos"]):
            name = expected["name"]
            names[name] = nodes[nodes.index(combo)-1]
            names[name+"/editor"] = combo
            arrows = buttons("Open "+name)
            check(name+" arrow", [n["focused"] for n in arrows], [expected["arrowFocused"]])
            if len(arrows) == 1:
                names[name+"/arrow"] = arrows[0]
            for field in ("expanded", "focused", "value"):
                check(name+" "+field, combo[field], expected[field])
            sel = combo["selection"]
            a, b = expected["selection"]
            check(name+" selection", [sel["text"], sel["caret"], sel["composing"]],
                  [expected["value"][a:b], b, False])
            controls = combo["controls"]
            desc = expected["desc"]
            check(name+" controls", bool(controls), expected["expanded"])
            check(name+" active", combo["activeDescendant"], controls+"-"+desc[0] if desc and controls else desc)
            if expected["expanded"]:
                assert expected["popup"] == "menu"
                menus = by_role("Menu")
                check(name+" owner", [n["elementId"] for n in menus], [controls])
                if len(menus) == 1:
                    names[name+"/popup"] = menus[0]
                rows = by_role("MenuItemCheckbox")
                check(name+" options", [(n["label"], n["checked"], n["disabled"]) for n in rows],
                      [(opt["text"], opt["checked"]=="true", opt["disabled"]) for opt in expected["items"]])
                for row in rows:
                    label = name+"/"+row["label"]
                    names[label] = row
                    names[label+"/mark"] = nodes[nodes.index(row)+1]
        check("visible boxes", sorted(names), sorted(boxes))
        for label in sorted(names.keys() & boxes.keys()):
            err = max(abs(a-b) for a,b in zip(edges(names[label]["layoutBounds"]), edges(boxes[label])))
            summary["boxes"] += 1
            summary["maxEdge"] = max(err, summary["maxEdge"])
            if err > 1:
                report["issues"].append([key,i,"geometry",label,err])
        scores = pixels(matrix, key, i, scale, state)
        summary["frames"].append(scores)
        for score in scores:
            if score["flagged"]:
                report["issues"].append([key,i,"pixels",score["name"],score["over8"],score["flatPeak"]])
    print(key, summary["steps"], summary["boxes"], summary["maxEdge"], len(report["issues"]), flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    matrix = VisualMatrix("comboboxes", prefix="combo-multiple")
    result = capture(matrix)
    references = check_reference(matrix)
    for job in matrix.jobs:
        key = job["id"]
        compare(matrix, key, job["scale"], result[key], references[key])
    matrix.finish()
    raise SystemExit(int(bool(matrix.report["issues"])))
