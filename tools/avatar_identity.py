"""Verify a single accessible identity, dynamic names and keyboard traversal."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

cli,renderer,engine = sys.argv[1:]
app = Path("examples/avatar")
out = Path("target") / ("avatar-identity-"+engine)
out.mkdir(parents=True,exist_ok=True)
for name in ("lib.rs","Identity.ruvue","identity.json"):
    shutil.copyfile(app/name,out/name)
manifest = out/"Cargo.toml"
manifest.write_bytes((app/"Cargo.toml").read_bytes().replace(b"App.ruvue",b"Identity.ruvue"))
for theme in ("light","dark"):
    for scale in (1,2):
        cmd = [cli,"test","--manifest-path",str(manifest),"--ruvis-path",renderer,"--theme",theme,
               "--scale",str(scale),"--engine",engine,"--scenario",str(out/"identity.json"),"--json"]
        data = json.loads(subprocess.run(cmd,capture_output=True,timeout=120).stdout)
        (out/f"{theme}-{scale}.json").write_bytes(json.dumps(data).encode())
        if not data["ok"] or data["diagnostics"] or data["engine"]!=engine:
            raise ValueError(data["diagnostics"])
        if len(data["steps"])!=16 or not all(s["ok"] for s in data["steps"]):
            raise ValueError("Incomplete identity trace")
        for i in (0,1,2,3,13):
            item = data["steps"][i]["semantics"]
            if item["role"]!="Image" or item["accessibilityHidden"] or item["focused"]:
                raise ValueError(item)
        print(engine,theme,scale,len(data["steps"]))
