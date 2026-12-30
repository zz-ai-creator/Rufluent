"""Score the Gallery contact card in card-local coordinates against React."""
from pathlib import Path
import hashlib
import json
import math
import sys
import tempfile
from PIL import Image, ImageChops

if not __debug__:
    raise RuntimeError("Enable assertions")


def read(path):
    return json.loads(path.read_bytes())


def edges(b):
    return b["x"], b["y"], b["x"] + b["width"], b["y"] + b["height"]


def compare(source, reference, out, key, trees):
    scale = int(key[-1])
    web = read(reference / (key + ".json"))
    assert web["version"] == "9.75.0"
    assert [s["i"] for s in web["states"]] == [1, 8, 13, 15, 23]
    issues = []
    records = []
    for state, nodes in zip(web["states"], trees, strict=True):
        i = state["i"]
        web_file = reference / f"{key}-{i}.png"
        assert state["hashes"] == [hashlib.sha256(web_file.read_bytes()).hexdigest()] * 5
        native_file = source / f"{key}-contact" / f"{i}.png"
        ui = state["ui"]
        boxes = ui["boxes"]

        def by(role, label):
            item, = [n for n in nodes if (n["role"], n["label"]) == (role, label)]
            return item

        group = by("RadioGroup", "Contact policy")
        field = by("TextInput", "Review contact")
        required = by("Radio", "Required")
        optional = by("Radio", "Optional")
        hint, = [n for n in nodes if n["elementId"] == field["describedBy"]]
        label, = [n for n in nodes if n["elementId"] == field["labelledBy"]]

        def contains(node):
            x, y, right, bottom = edges(node["bounds"])
            for child in (group, label, field, hint):
                left, top, r, b = edges(child["bounds"])
                if left < x or top < y or r > right or b > bottom:
                    return False
            return True

        card = min((n for n in nodes if n["type"] == "div" and contains(n)),
                   key=lambda n: n["bounds"]["width"] * n["bounds"]["height"])
        actual = [n["bounds"] for n in [card, label, group, optional, required, field, hint]]
        for prop, value in dict(value=field["value"], required=field["required"], invalid=field["invalid"],
                                description=field["describedBy"], focused=field["focused"],
                                radioFocus=required["focused"], policy="required" if required["checked"] else "optional").items():
            if ui[prop] != value:
                issues.append([i, prop, value, ui[prop]])
        assert optional["checked"] != required["checked"]
        names = {"radiogroup": group["label"], "textbox": field["label"]}
        assert all(any(n["role"]["value"] == r and n["name"]["value"] == name for n in state["ax"])
                   for r, name in [*names.items(), ("radio", optional["label"]), ("radio", required["label"])])
        dx, dy = (actual[0][k] - boxes[0][k] for k in ("x", "y"))
        assert dx.is_integer() and dy.is_integer()
        shifts = (int(dx), int(dy)) * 2
        with Image.open(web_file) as a, Image.open(native_file) as b:
            expected, rendered = a.convert("RGB"), b.convert("RGB")
        record = dict(i=i, regions=[], native=hashlib.sha256(native_file.read_bytes()).hexdigest())
        for j, (box, other) in enumerate(zip(boxes, actual, strict=True)):
            err = max(abs(v + shift - u) for v, u, shift in zip(edges(box), edges(other), shifts))
            if err > 1:
                issues.append([i, box["selector"], "edge", err])
            crop = tuple(math.floor((v-4)*scale) if p < 2 else math.ceil((v+4)*scale)
                         for p, v in enumerate(edges(box)))
            target = tuple(v + shift * scale for v, shift in zip(crop, shifts))
            assert 0 <= target[0] < target[2] <= rendered.width and 0 <= target[1] < target[3] <= rendered.height
            diff = ImageChops.difference(expected.crop(crop), rendered.crop(target))
            if not j:
                diff.save(out / f"{key}-{i}-diff.png")
            r, g, b = diff.split()
            hist = ImageChops.lighter(ImageChops.lighter(r, g), b).histogram()
            count = sum(hist[9:])
            peak = max(k for k, n in enumerate(hist) if n)
            record["regions"].append(dict(selector=box["selector"], edge=err, peak=peak, over8=count, total=sum(hist)))
            if count * 100 > sum(hist):
                issues.append([i, box["selector"], "pixels", count, sum(hist)])
        for name, x, y in [("stroke", boxes[0]["width"] / 2, 0), ("fill", 12, 12)]:
            u, v = [round((boxes[0][k] + n) * scale) for k, n in (("x", x), ("y", y))]
            flat = expected.getpixel((u, v))
            color = rendered.getpixel((u + int(dx)*scale, v + int(dy)*scale))
            record[name] = [flat, color]
            if max(abs(a-b) for a, b in zip(flat, color)) > 1:
                issues.append([i, name, flat, color])
        records.append(record)
    return dict(records=records, issues=issues)


def main(root, reference):
    out = Path(tempfile.mkdtemp(dir="target/rust", prefix="contact-audit-"))
    print(out)
    cases = read(root / "trace.json")["cases"]
    results = {}
    for case in cases:
        if not case["id"].endswith("-contact"):
            continue
        key = case["id"].removesuffix("-contact")
        assert key not in results and case["exitCode"] == 0 and case["result"]["ok"]
        result = case["result"]
        assert result["behavior"] == "rust" and not result["requiresVm"]
        assert result["backend"] == "ruvis" and result["engine"] == "native"
        assert len(result["steps"]) == 34 and all(s["ok"] for s in result["steps"])
        trees = [s["elements"] for s in result["steps"] if s["action"] == "tree"]
        results[key] = compare(root, reference, out, key, trees)
    assert set(results) == {"light-1", "light-2", "dark-1", "dark-2"}
    (out / "report.json").write_bytes(json.dumps(results, indent=2).encode())
    for key, case in results.items():
        print(key, len(case["records"]), "states,", len(case["issues"]), "issues")
    return int(any(v["issues"] for v in results.values()))


if __name__ == "__main__":
    sys.exit(main(*map(Path, sys.argv[1:])))
