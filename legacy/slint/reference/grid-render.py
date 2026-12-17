"""Run the virtual-grid renderer serially on private Windows desktops."""
import csv
import os
from pathlib import Path
import statistics
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"reference"))
from hidden_viewer import run_hidden
os.environ.update(SLINT_BACKEND="winit-skia-software", SLINT_SCALE_FACTOR="1")
out = root/".local/grid-render"
out.mkdir(exist_ok=True)
results={}
for total,selected,eager in [(1000,0,False),(100000,0,False),(100000,3,False),(1000,1000,False),
                             (100000,100000,True),(100000,100000,False)]:
    mode="eager" if eager else "deferred"
    file = out/f"{total}-{selected}-{mode}.csv"
    run_hidden(root/".local/text-cargo/debug/grid-render.exe",total,selected,file,*(["--eager"] if eager else []),timeout=65)
    with file.open(encoding="utf8") as f:
        data=[{k:int(v) for k,v in row.items()} for row in csv.DictReader(f)]
    assert len(data)==34
    samples=data[2:]
    ms=[r["microseconds"]/1000 for r in samples]
    assert len({r["hash"] for r in samples})==len(samples)
    assert all(r["reads"]<=14 and r["rendered"]<=14 for r in data)
    results[total,selected,mode]=data
    print(total,selected,mode,"first ms",data[0]["microseconds"]/1000,"p50",round(statistics.median(ms),2),
          "p95",round(sorted(ms)[30],2),"private MiB",round(max(r["private"] for r in samples)/2**20,1),
          "max reads",max(r["reads"] for r in samples),"rows",max(r["rendered"] for r in samples),flush=True)

before=results[100000,100000,"eager"]
after=results[100000,100000,"deferred"]
assert [r["hash"] for r in before]==[r["hash"] for r in after]
assert statistics.median(r["microseconds"] for r in after[2:]) < statistics.median(r["microseconds"] for r in before[2:])
assert max(r["private"] for r in after)<max(r["private"] for r in before)
print("All 34 body hashes match across accessibility modes")
