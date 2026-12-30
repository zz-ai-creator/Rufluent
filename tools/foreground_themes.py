"""Check default foreground tokens and distinct pointer states without a Gallery build."""
import json
import math
from PIL import Image, ImageChops
from visual_matrix import VisualMatrix, digest


MODES = ("custom", "standard", "restore")
STATES = ("rest", "hover", "press")


def run(matrix):
    for theme in ("light", "dark"):
        for scale in (1, 2):
            key = f"{theme}-{scale}"
            actions = []
            for mode in MODES:
                if mode != "custom":
                    actions.extend([{"pointerMove": [64, 32]}, {"pointerDown": [64, 32]},
                                    {"pointerUp": [64, 32]}, {"pointerMove": [1, 1]}])
                for state in STATES:
                    if state == "hover":
                        actions.append({"pointerMove": [124, 336]})
                    if state == "press":
                        actions.append({"pointerDown": [124, 336]})
                    png = matrix.root / f"{key}-{mode}-{state}.png"
                    actions.extend([{"advanceMs": 600}, {"tree": True}, {"screenshot": png.as_posix()}])
                actions.extend([{"pointerMove": [1, 1]}, {"pointerUp": [1, 1]}])
            matrix.add(key, theme, scale, actions, motion="reduce")
    return matrix.run(source="examples/themes/src/Foregrounds.rv")


def targets(nodes):
    def box(n):
        b = n["layoutBounds"]
        return tuple(b[k] for k in ("x", "y", "width", "height"))

    def one(label, kind):
        match, = [box(n) for n in nodes if n["label"] == label and n["type"] == kind]
        return match

    def contains(a, b):
        return all(a[i] <= b[i] and b[i]+b[i+2] <= a[i]+a[i+2] for i in (0, 1))

    def containers(kind, *items):
        return [box(n) for n in nodes if n["type"] == kind and all(contains(box(n), b) for b in items)]

    result = {k: one(k, "button") for k in ("Calendar", "Inbox", "Details", "Dismiss")}
    result.update({k: one(k, "span") for k in ("Home", "Files", "Locked")})
    result.update({k: one(k, "div") for k in ("Projects", "Archive")})
    result["Workspace"] = min(containers("div", one("Workspace", "span")), key=lambda b: b[2]*b[3])
    for name in ("Design", "Finance", "Draft"):
        result[name] = max(containers("span", one(name, "span")), key=lambda b: b[2]*b[3])
    result["Sharing"] = min(containers("div", one("Sharing", "span"), result["Dismiss"]), key=lambda b: b[2]*b[3])
    caption = one("Sharing", "span")
    result["Symbol"] = max((box(n) for n in nodes if n["type"] == "span"
                            and contains(result["Sharing"], box(n)) and box(n)[0] < caption[0]),
                           key=lambda b: b[2]*b[3])
    result["Arrow"], = [box(n) for n in nodes if n["type"] == "span"
                        and contains(result["Projects"], box(n)) and box(n)[2] > 0]
    return result


def crop(image, box, scale):
    x, y, w, h = box
    left, top = math.floor((x-4)*scale), math.floor((y-4)*scale)
    right, bottom = math.ceil((x+w+4)*scale), math.ceil((y+h+4)*scale)
    assert 0 <= left < right <= image.width and 0 <= top < bottom <= image.height
    return image.crop((left, top, right, bottom))


def verify_palette(states):
    # Default themes alias several tokens. A reference which never applied the
    # override or did not enter :active must not validate hard-coded defaults.
    rest = states["custom-rest"]["row"]
    standard = states["standard-rest"]["row"]
    main = rest["Projects"]["color"]
    assert main != standard["Projects"]["color"]
    for name in ("Calendar", "Workspace", "Inbox", "Files", "Archive", "Design",
                 "Finance", "Details", "Symbol", "Dismiss"):
        assert rest[name]["color"] == main
    for name in ("Home", "Locked", "Draft"):
        assert rest[name]["color"] == standard[name]["color"] != main
    for state in STATES:
        assert states["custom-"+state]["row"] == states["restore-"+state]["row"]
    colors = {states["custom-"+state]["row"][name]["color"]
              for state in STATES for name in ("Projects", "Arrow")}
    assert len(colors) == 6


def inspect(matrix, key, result):
    scale = int(key[-1])
    meta = matrix.args.reference / (key + ".json")
    web = json.loads(meta.read_bytes())
    assert web["version"] == "9.75.0" and web["browser"].startswith("159.")
    verify_palette(web["states"])
    report = matrix.report["cases"][key] = {"reference": digest(meta), "frames": {}}
    frames = [step["elements"] for step in result["steps"] if "elements" in step]
    assert len(frames) == len(web["states"]) == len(MODES)*len(STATES)
    first = {}

    def issue(*details):
        matrix.report["issues"].append([key, frame, *details])

    for mode in MODES:
        for state in STATES:
            frame = f"{mode}-{state}"
            name = f"{key}-{frame}.png"
            web_path, app_path = matrix.args.reference / name, matrix.root / name
            reference = web["states"][frame]
            assert reference["hashes"] == [digest(web_path)] * 5
            nodes = frames.pop(0)
            positions = targets(nodes)
            row = reference["row"]
            assert positions.keys() == row.keys()
            geometry = [(n["label"], n["role"], n["layoutBounds"], n["bounds"]) for n in nodes]
            if mode == "custom":
                first[state] = geometry, digest(app_path)
            else:
                if geometry != first[state][0]:
                    issue("geometry changed")
                if mode == "restore" and digest(app_path) != first[state][1]:
                    issue("restore changed")
            with Image.open(web_path) as a, Image.open(app_path) as b:
                assert a.size == b.size == (800*scale, 440*scale)
                browser, native = a.convert("RGB"), b.convert("RGB")
            scores = report["frames"][frame] = {}
            for label, app_box in positions.items():
                web_box = row[label]["box"]
                # The React header is in a portal. Compare all of its slots in
                # header coordinates. The other samples share window coordinates.
                def edges(box, header):
                    x, y, w, h = box
                    if label in ("Sharing", "Symbol", "Dismiss"):
                        x, y = x-header[0], y-header[1]
                    return x, y, x+w, y+h

                expected = edges(web_box, row["Sharing"]["box"])
                actual = edges(app_box, positions["Sharing"])
                if max(abs(x-y) for x, y in zip(expected, actual)) > 1:
                    issue(label, "layout", expected, actual)
                web_crop, app_crop = crop(browser, web_box, scale), crop(native, app_box, scale)
                assert web_crop.size == app_crop.size, (key, frame, label, web_box, app_box)
                r, g, b = ImageChops.difference(web_crop, app_crop).split()
                peak = ImageChops.lighter(ImageChops.lighter(r, g), b)
                count, area = sum(peak.histogram()[9:]), peak.width*peak.height
                scores[label] = dict(web=web_box, native=app_box, color=row[label]["color"],
                                     peak=peak.getextrema()[1], over=count, area=area)
                if count*100 > area:
                    issue(label, "pixels", count, area)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    m = VisualMatrix("themes", prefix="foreground-themes")
    for key, result in run(m).items():
        inspect(m, key, result)
    (m.out / "report.json").write_text(json.dumps(m.report, indent=2), encoding="utf-8")
    print("Issues", len(m.report["issues"]), m.report["issues"][:3])
    raise SystemExit(int(bool(m.report["issues"])))
