"""Audit both engines against the same stable React frames, including failed samples."""
from pathlib import Path
import json
import sys

from PIL import Image, ImageChops
from evidence import digest


def difference(a, b):
    if a.size != b.size:
        raise ValueError("Frame size mismatch")
    delta = ImageChops.difference(a, b)
    union = ImageChops.lighter(ImageChops.lighter(*delta.split()[:2]), delta.split()[2])
    return {"count": a.width*a.height-union.histogram()[0],
            "peak": [high for _, high in delta.getextrema()], "box": delta.getbbox()}


def verify_reference(root):
    data = json.loads((root / "stability.json").read_bytes())
    if not data["ok"] or data["reference"] != digest(root / "reference.json"):
        raise ValueError("Unstable or missing browser reference")
    assert len(data["hashes"]) == 12
    for name, expected in data["hashes"].items():
        assert digest(root / name) == expected


def stable_case(records):
    return len(records) == 3 and all(
        r["round"] == i and r["photo"]["count"] == 0 and r["aboveFocus"]["count"] == 0
        and set(r["crossRun"]) == {"on", "off", "restored"}
        and all(d["count"] == 0 for d in r["crossRun"].values())
        for i, r in enumerate(records)
    )


def audit(task, key, states, root):
    cases = {}
    for engine in ("quickjs", "v8"):
        folder = Path("target/avatar-" + task + "-" + engine)
        trace = json.loads((folder / (key + ".json")).read_bytes())
        steps = json.loads((folder / (key + "-steps.json")).read_bytes())
        assert len(steps) == len(trace["steps"]) == (7 if task == "badge" else 17)
        assert trace["engine"] == engine and trace["ok"] and not trace["diagnostics"]
        assert all(s["ok"] for s in trace["steps"])
        cases[engine] = {}
        for state in states:
            suffix = "-" + state["state"] if task == "status" else ""
            name = key + suffix + ".png"
            browser = root / name
            assert state["hashes"] == [digest(browser)] * 5
            expected = Image.open(browser).convert("RGB")
            path = folder / name
            actual = Image.open(path).convert("RGB")
            if task == "status":
                for row in state["boxes"]:
                    badge = row["badge"]
                    if badge:
                        point = tuple(round((badge[k]+badge[d]/2)*int(key[-1]))
                                      for k, d in (("x","width"), ("y","height")))
                        if actual.getpixel(point) != expected.getpixel(point):
                            raise ValueError((key, engine, name, "badge center", point))
                crop = (0, 0, actual.width, 112*int(key[-1]))
                actual, expected = actual.crop(crop), expected.crop(crop)
            cases[engine][name] = {"sha256": digest(path), **difference(expected, actual)}
    return cases


def main():
    status = Path("target/avatar-status-web")
    gate = json.loads((status / "stability.json").read_bytes())
    if gate["ok"]:
        verify_reference(status)
    else:
        # A failed launch blocks that case. Never substitute a later launch for the first.
        status = status / gate["batch"] / "0"
    rows = {}
    failed = not gate["ok"]
    for task in ("badge", "status"):
        root = status if task == "status" else Path("target/avatar-badge-web")
        ref = json.loads((root / "reference.json").read_bytes())
        assert ref["version"] == "9.75.0"
        for key in ("light-1", "light-2", "dark-1", "dark-2"):
            if task == "status" and not stable_case(gate["cases"][key]):
                failed = True
                rows[task + "-" + key] = {"blocked": "unstable reference", "batch": gate["batch"]}
                print(task, key, "unstable browser frames")
                continue
            states = ref["cases"][key]
            data = audit(task, key, [states] if task == "badge" else states, root)
            assert data["quickjs"].keys() == data["v8"].keys()
            match = data["quickjs"] == data["v8"]
            failed |= not match or any(m["count"] for m in data["quickjs"].values())
            print(task, key, match, [m["count"] for m in data["quickjs"].values()])
            rows[task + "-" + key] = {"equal": match, **data}
    Path("target/avatar-badge-comparison.json").write_bytes(json.dumps(rows, indent=2).encode())
    return failed


if __name__ == "__main__":
    sys.exit(main())
