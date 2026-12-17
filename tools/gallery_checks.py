"""Check both Gallery input paths, model changes, themes and language samples."""
import argparse
import json
import os
from pathlib import Path
import subprocess

from PIL import Image

from evidence import digest


def verify_events(result,scenario):
    if not result["ok"] or result.get("diagnostics"):
        raise ValueError(result.get("diagnostics"))
    steps=result["steps"]
    if [s["action"] for s in steps]!=[next(iter(s)) for s in scenario] or not all(s["ok"] for s in steps):
        raise ValueError("Incomplete scenario")
    events=result["events"]
    if [e["sequence"] for e in events]!=list(range(1,len(events)+1)):
        raise ValueError("Dropped or reordered events")
    expected = [
        ("update:modelValue","select"),("pressed","Fields"),("update:modelValue","Robin"),
        ("pressed","Options"),("update:modelValue",False),("change",False),
        ("pressed","Buttons"),("pressed","Primary"),("update:modelValue",True),
        ("update:modelValue",False),("update:modelValue","Dark"),("tabSelect","Dark"),
        ("update:modelValue","Light"),("tabSelect","Light"),("pressed","Status"),
        ("pressed","Advance"),("pressed","Typography"),("update:modelValue","Arabic"),
        ("tabSelect","Arabic"),("pressed","Fields")
    ]
    if [(e["name"],e["args"]) for e in events]!=[(name,[value]) for name,value in expected]:
        raise ValueError("Unexpected Gallery event trace")
    return events


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cli",type=Path)
    parser.add_argument("--ruvis-path",type=Path)
    args=parser.parse_args()
    os.environ["CARGO_NET_OFFLINE"]="true"
    output=Path("target/gallery-checks")
    output.mkdir(parents=True,exist_ok=True)
    base=Path("apps/gallery")
    files=[Path("tools/gallery_checks.py"),base/"src/App.ruvue",base/"smoke.json",base/"pointer.json",
           base/"Cargo.toml",Path("crates/rufluent/Cargo.toml"),Path("crates/rufluent/src/index.ts"),
           *sorted(Path("crates/rufluent").rglob("*.ruvue"))]
    report=dict(cliSha256=digest(args.cli),sources={p.as_posix():digest(p) for p in files},cases={})
    expected=None
    for engine in ("quickjs","v8"):
        cmd=[str(args.cli),"test","-p","rufluent-gallery","--engine",engine,"--theme","light","--json"]
        if args.ruvis_path:
            cmd.extend(["--ruvis-path",str(args.ruvis_path)])
        for name in ("smoke","pointer"):
            scenario=json.loads((base/(name+".json")).read_bytes())
            command=cmd+([] if name=="smoke" else ["--scenario",str((base/"pointer.json").resolve())])
            result=subprocess.run(command,capture_output=True,timeout=240)
            data=json.loads(result.stdout)
            events=verify_events(data,scenario)
            if result.returncode or data["engine"]!=engine or (expected is not None and events!=expected):
                raise ValueError("Inconsistent engine or event trace")
            expected=events
            report["cases"][engine+"-"+name]=dict(steps=len(scenario),events=events)
            print(engine,name,len(scenario),len(events),flush=True)
        def shot(label):
            return {"screenshot":(output/f"{engine}-{label}.png").as_posix()}
        states=[shot("home"),{"click":"Dark"},shot("dark"),{"click":"Light"},shot("light"),
                {"click":"Search components"},{"type":"zzzz"},{"assertVisible":"Try another component name."},
                {"click":"Clear search"},{"click":"Typography"}]
        for lang,text in (("English","Hello, world"),("Chinese","你好，世界"),("Japanese","こんにちは世界"),("Arabic","مرحبا بالعالم")):
            states.extend([{"click":lang},{"assertVisible":text},shot(lang)])
        path=output/(engine+".json")
        path.write_text(json.dumps(states),encoding="utf8")
        result=subprocess.run([data["executable"],json.dumps(dict(command="test",theme="light",scale=1,scenario=str(path)))],
                              capture_output=True,check=True,timeout=45)
        replay=json.loads(result.stdout)
        if len(replay["steps"])!=len(states) or not all(s["ok"] for s in replay["steps"]):
            raise ValueError(replay.get("diagnostics"))
        images={}
        for label in ("home","dark","light","English","Chinese","Japanese","Arabic"):
            image=output/f"{engine}-{label}.png"
            with Image.open(image) as im:
                if im.size!=(960,640) or im.convert("RGB").getpixel((880,555))!=((41,41,41) if label=="dark" else (255,255,255)):
                    raise ValueError("Unexpected Gallery surface "+label)
            images[label]=digest(image)
        report["cases"][engine+"-visual"]=images
    if report["cases"]["quickjs-visual"]!=report["cases"]["v8-visual"]:
        raise ValueError("Different Gallery captures")
    Path("catalog/gallery.json").write_bytes((json.dumps(report,indent=2)+"\n").encode())


if __name__=="__main__":
    main()
