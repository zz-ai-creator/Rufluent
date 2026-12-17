"""Compare standard-mode Table before keyboard input, without activating a window."""
from pathlib import Path
import json, math, subprocess
import numpy as np
from PIL import Image
from hidden_viewer import run_hidden

repo=Path(__file__).resolve().parents[1]
d=repo/".local/table"
subprocess.run(["node","reference/table.cjs","--standard"],cwd=repo,check=True,timeout=60)
scores=[]
for case in json.loads((d/"tests.json").read_text(encoding="utf8")):
    index=case["id"]
    state=d/f"static-{index}.json"
    state.write_text(json.dumps({k:case[k] for k in ("dark","rtl","flex")}),encoding="utf8")
    output=d/f"static-{index}.png"
    run_hidden(repo/".local/bin/slint-viewer.exe","--edition","1.19","--style","fluent",
               "--backend","winit-skia-software","--load-data",state,"--screenshot",output,
               repo/"gallery/only-table.slint")
    with Image.open(d/f"{index}-0.png") as a, Image.open(output) as b:
        assert a.size==b.size==(640,520)
        diff=np.abs(np.array(a.convert("RGB"),float)-np.array(b.convert("RGB"),float))
    for name,x,y,w,h in case["steps"][0]["boxes"]:
        score=diff[int(y):math.ceil(y+h),int(x):math.ceil(x+w)].mean()
        scores.append((round(float(score),4),index,name,x,y))
        if name=="fui-TableRow" and y<372:
            edge=int(y+h)-int(case["flex"])
            scores.append((round(float(diff[edge,20:620].mean()),4),index,"edge",x,y))
print(len(scores),"regions",sorted(scores,reverse=True)[:5])
assert len(scores)==520 and {s[1] for s in scores}==set(range(8)) and max(scores)[0]<10
