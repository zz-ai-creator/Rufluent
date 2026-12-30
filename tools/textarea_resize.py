"""Four Fluent resize modes in fixed and flexible fields, one atlas per state."""
import json
from pathlib import Path
from PIL import Image, ImageChops
from visual_matrix import VisualMatrix, digest

if not __debug__:
    raise RuntimeError("Enable assertions")

m = VisualMatrix("textareas", prefix="textarea-resize")
ref = m.args.reference
profiles = {}
flexible = None
limits = None
modes = ["none", "horizontal", "vertical", "both"]
m.report["references"] = {}
for theme in ("light", "dark"):
    for scale in (1, 2):
        key = f"{theme}-{scale}"
        record = ref / f"{key}.json"
        web = json.loads(record.read_bytes())
        assert web["version"] == "9.75.0"
        m.report["references"][key] = digest(record)
        if flexible is None:
            flexible = web.get("flexible", False)
        assert type(flexible) is bool and flexible == web.get("flexible", False)
        if limits is None:
            limits = web.get("limits", False)
        assert type(limits) is bool and limits == web.get("limits", False)
        assert not limits or flexible
        drags = [[20,16],[-32,-32],[20,268],[-12,-16],[-24,-260]] if limits else [[20,16]]
        assert web.get("drags", None if limits else drags) == drags
        sizes = ["small", "medium", "large"] if limits else ["medium"]
        states = web["states"]
        assert len(states) == len(drags) + 1
        profiles[key] = states, scale
        steps = []
        for i, state in enumerate(states):
            assert [f["mode"] for f in state["fields"]] == modes * len(sizes)
            for index, f in enumerate(state["fields"]):
                size = sizes[index // len(modes)]
                assert f["label"] == (size + "-" if limits else "") + f["mode"]
                if limits:
                    w, h = f["bounds"][2:]
                    minimum = {"small": 40, "medium": 52, "large": 64}[size]
                    width = [198, 218, 198, 218, 206, 198][i]
                    height = [minimum, minimum+16, minimum, 5*minimum, 5*minimum-16, minimum][i]
                    assert w == (width if f["mode"] in ("horizontal", "both") else 198)
                    assert h == (height if f["mode"] in ("vertical", "both") else minimum)
                steps.append({"inspect": f["label"]})
            name = f"{key}-{i}.png"
            assert state["frames"] == [digest(ref / name)] * 5
            steps.append({"screenshot": (m.root / name).as_posix()})
            if i < len(drags):
                dx, dy = drags[i]
                fields = state["fields"]
                for f in (reversed(fields) if flexible else fields):
                    x, y, w, h = f["bounds"]
                    a, b = x+w-4, y+h-4
                    steps.extend([{"pointerMove": [a,b]}, {"pointerDown": [a,b]},
                                  {"pointerMove": [a+dx,max(4,b+dy)]}, {"pointerUp": [a+dx,max(4,b+dy)]}])
                steps.extend([{"pointerMove": [4,4]}, {"pointerDown": [4,4]}, {"pointerUp": [4,4]}])
        m.add(key, theme, scale, steps)

if m.args.recheck:
    assert json.loads((m.root / "report.json").read_bytes())["references"] == m.report["references"]
fixture = "ResizeFlex.rv" if flexible else "Resize.rv"
source = Path("examples/textareas/src") / ("ResizeLimits.rv" if limits else fixture)
viewport = 1016 if flexible else 816
for key, data in m.run(source=source).items():
    assert data["behavior"] == "rust" and not data["requiresVm"]
    states, scale = profiles[key]
    assert len(data["steps"]) == (333 if limits else 29) and all(s["ok"] for s in data["steps"])
    checks = iter(s for s in data["steps"] if s["action"] == "inspect")
    rows = m.report["cases"][key] = []
    for i, state in enumerate(states):
        path = ref / f"{key}-{i}.png"
        zones = m.regions(path, scale, ref / f"{key}.json", f"/states/{i}/frames")
        if flexible:
            m.pairs[-1]["id"] = m.package + ("/limits/" if limits else "/flex/") + path.name
        a = Image.open(path).convert("RGB")
        b = Image.open(m.root / path.name).convert("RGB")
        assert a.size == b.size == (viewport*scale, (1080 if limits else 128)*scale)
        r, g, blue = ImageChops.difference(a,b).split()
        delta = ImageChops.lighter(ImageChops.lighter(r,g),blue)
        for f in state["fields"]:
            label = f["label"]
            step = next(checks)
            assert step["label"] == label and step["selection"]["display"] == ""
            actual = [step["layoutBounds"][k] for k in ("x","y","width","height")]
            x,y,w,h = f["bounds"]
            err = max(abs(v-u) for v,u in zip(actual,f["bounds"],strict=True))
            if err > 1:
                m.report["issues"].append([key,i,label,"bounds",actual,f["bounds"]])
            row = dict(label=label, state=i, bounds=actual, error=err)
            rows.append(row)
            for part, box in [("field",[x-4,y-4,w+8,h+8]), ("grip",[x+w-12,y+h-12,12,12])]:
                zones.append(dict(name=label+" "+part, box=box))
                l,t,width,height = box
                crop = delta.crop(tuple(v*scale for v in (l,t,l+width,t+height)))
                count = sum(crop.histogram()[9:])
                row[part] = dict(over8=count, peak=crop.getextrema()[1])
                if count > width*height*scale*scale*.01:
                    m.report["issues"].append([key,i,label,part,count])
m.finish()
raise SystemExit(int(bool(m.report["issues"])))
