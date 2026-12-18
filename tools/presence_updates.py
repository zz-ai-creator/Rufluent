"""Replay keyed status and size changes without changing any of the 96 IDs."""
import json
from pathlib import Path
import sys

from PIL import Image, ImageChops
from evidence import digest
import preview


def rotate(original, scale):
    result = Image.new("RGB", original.size)
    side = 48*scale
    for index in range(96):
        source = (index+49)%96
        x,y = source%6*side,source//6*side
        result.paste(original.crop((x,y,x+side,y+side)),(index%6*side,index//6*side))
    return result


def main(cli,renderer,engine):
    root = Path("target/presence-badge")
    entry = Path("examples/presence-badge/Updates.ruvue")
    baseline = Path(f"target/presence-badge/presence-badge-{engine}.json")
    reference = json.loads(baseline.read_bytes())
    files = [baseline,entry,Path("apps/fixtures/presence-badge/Updates.ruvue"),
             Path("crates/rufluent/components/RButton.ruvue"),Path("tools/presence_updates.py")]
    report = dict(engine=engine,cliSha256=digest(Path(cli)),cases={},issues=[],
                  sources={p.as_posix():digest(p) for p in files})
    assert report["cliSha256"]==reference["cliSha256"]
    for key,case in reference["cases"].items():
        theme,ratio = key.split("-")
        scale = int(ratio)
        path = root/f"{key}-{engine}-all-0.png"
        assert case["fullCaptures"]==[digest(path)]*3
        original = Image.open(path).convert("RGB")
        moved = rotate(original,scale)
        assert ImageChops.difference(original,moved).getbbox()
        paths = [root/f"{key}-{engine}-update-{i}.png" for i in range(5)]
        steps = [{"screenshot":paths[0].as_posix()}]
        for output in paths[1:]:
            steps.extend([{"click":"Rotate"},{"screenshot":output.as_posix()}])
        scenario = root/f"{key}-{engine}-updates.json"
        scenario.write_text(json.dumps(steps))
        cmd = [cli,"test",str(entry),"--backend","ruvis","--ruvis-path",renderer,
               "--theme",theme,"--scale",ratio,"--engine",engine,"--scenario",str(scenario),"--json"]
        proc = preview.run(cmd,capture_output=True,encoding="utf8",timeout=150)
        data = json.loads(proc.stdout)
        if proc.returncode or not data["ok"]:
            raise RuntimeError(data["diagnostics"])
        assert len(data["steps"])==len(steps) and all(s["ok"] for s in data["steps"])
        activations = [e["args"] for e in data["events"] if e["name"]=="pressed"]
        assert activations==[["Rotate"]]*4,activations
        captures=[]
        for i,output in enumerate(paths):
            image = Image.open(output).convert("RGB")
            assert image.size==(288*scale,800*scale)
            area = image.crop((0,0,*original.size))
            diff = ImageChops.difference(area,moved if i%2 else original)
            changed = sum(n for n,c in diff.getcolors(diff.width*diff.height) if c!=(0,0,0))
            if changed:
                report["issues"].append([key,i,changed])
            captures.append(dict(image=digest(output),changedPixels=changed))
        report["cases"][key]=dict(activations=activations,captures=captures)
    Path(f"target/presence-badge/presence-updates-{engine}.json").write_bytes((json.dumps(report,indent=2)+"\n").encode())
    print(engine,report["issues"])
    return int(bool(report["issues"]))


if __name__=="__main__":
    sys.exit(main(*sys.argv[1:]))
