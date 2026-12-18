"""Audit independent browser launches and restoration before native comparison."""
import json
from pathlib import Path
import shutil
import sys

from PIL import Image
from avatar_badge_report import difference
from evidence import digest


def crop(rect, scale):
    return tuple(round(scale * v) for v in (rect["x"], rect["y"],
                 rect["x"] + rect["width"], rect["y"] + rect["height"]))


def audit(batch):
    root = batch.parent
    runs = [batch / str(i) for i in range(3)]
    refs = [json.loads((folder / "reference.json").read_bytes()) for folder in runs]
    report = {"ok": True, "batch": batch.name, "cases": {}, "hashes": {}}
    for key in ("light-1", "light-2", "dark-1", "dark-2"):
        scale = int(key[-1])
        records = report["cases"][key] = []
        first = {}
        for i, (folder, ref) in enumerate(zip(runs, refs, strict=True)):
            assert (ref["version"], ref["browser"]) == ("9.75.0", refs[0]["browser"])
            states = ref["cases"][key]
            assert [item["state"] for item in states] == ["on", "off", "restored"]
            frames = {}
            entry = {"round": i, "crossRun": {}}
            records.append(entry)
            for item in states:
                name = item["state"]
                path = folder / (key + "-" + name + ".png")
                assert item["hashes"] == [digest(path)] * 5
                frame = frames[name] = Image.open(path).convert("RGB")
                assert frame.size == (224*scale, 176*scale)
                if i == 0:
                    first[name] = frame
                    report["hashes"][path.name] = digest(path)
                delta = difference(first[name], frame)
                entry["crossRun"][name] = delta
                if delta["count"]:
                    report["ok"] = False
            on, restored = frames["on"], frames["restored"]
            assert states[0]["boxes"] == states[2]["boxes"]
            photo = crop(states[0]["boxes"][1]["avatar"], scale)
            entry["photo"] = difference(on.crop(photo), restored.crop(photo))
            # The first Tab activates a browser focus outline below the sample row.
            focus = states[2]["focus"]
            assert states[0]["focus"] is None and focus is not None
            top = round((focus["y"] - max(0, focus["stroke"] + focus["offset"])) * scale)
            box = (0, 0, on.width, top)
            band = (0, top, on.width, on.height)
            entry["aboveFocus"] = difference(on.crop(box), restored.crop(box))
            entry["focusAndControls"] = difference(on.crop(band), restored.crop(band))
            if entry["photo"]["count"] or entry["aboveFocus"]["count"]:
                report["ok"] = False
        print(key, [r["photo"]["count"] for r in records],
              [r["crossRun"]["on"]["count"] for r in records])
    if report["ok"]:
        for name in [*report["hashes"], "reference.json"]:
            shutil.copyfile(runs[0] / name, root / name)
        report["reference"] = digest(root / "reference.json")
    evidence = json.dumps(report, indent=2).encode()
    (batch / "stability.json").write_bytes(evidence)
    (root / "stability.json").write_bytes(evidence)
    return report["ok"]


if __name__ == "__main__":
    sys.exit(not audit(Path(sys.argv[1])))
