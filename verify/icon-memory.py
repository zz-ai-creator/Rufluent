from pathlib import Path
import argparse, csv, os, subprocess, statistics
parser=argparse.ArgumentParser()
parser.add_argument("--cycle",action="store_true")
parser.add_argument("--cycles",type=int,choices=(30,120),default=30)
args=parser.parse_args()
cycle=args.cycle
if args.cycles==120 and not cycle:
    parser.error("--cycles 120 requires --cycle")
counts=(100,) if args.cycles==120 else (100,400)
frames=range(2*args.cycles+1)
import psutil
root=Path(__file__).resolve().parents[1]
os.chdir(root)
env=dict(os.environ,RUFLUENT_BACKGROUND_TEST="1",SLINT_BACKEND="winit-skia-software",
         SLINT_STYLE="fluent",SLINT_SCALE_FACTOR="1.25",RUFLUENT_LCD="rgb")
subprocess.run(["python","-I","tools/windows-lcd.py"],check=True,env=env)
source=Path("base/fluent-buttons.slint").read_text(encoding="utf8")
needle="private property <bool> sample2x: "
assert source.count(needle)==1
source=source.replace("export component RFluentButton inherits Rectangle {",
    "export component RFluentButton inherits Rectangle { in property <bool> enhanced;")
source=source.replace(needle,needle+"root.enhanced && ")
source+="""
export component IconMemory inherits Window {
    width:480px; height:480px; background:#fff;
    in property <int> count;
    in property <int> tick;
    in property <bool> enhanced;
    out property <int> created;
    for i in root.count: RFluentButton {
        init => { root.created += 1; }
        x: mod(i,20)*24px; y: floor(i/20)*24px;
        width:24px; height:24px; size:small; appearance:subtle;
        enhanced:root.enhanced;
        ink: mod(root.tick,2)==0 ? #424242 : #0067bb;
        icon: mod(i,3)==0 ? @image-url("../icons/fluent/Edit20Regular.svg")
            : mod(i,3)==1 ? @image-url("../icons/fluent/Copy20Regular.svg")
            : @image-url("../icons/fluent/Delete20Regular.svg");
    }
}
"""
fixture=Path(".local/icon-memory.slint")
if not fixture.exists() or fixture.read_text(encoding="utf8")!=source:
    fixture.write_text(source,encoding="utf8")
subprocess.run(["cargo","build","--locked","--manifest-path","verify/text-lcd/Cargo.toml",
    "--target-dir",".local/text-cargo","--features","icon-memory","--bin","icon-memory"],env=env,check=True)
rows=[]
def measure(n,mode,run):
    child=subprocess.Popen([".local/text-cargo/debug/icon-memory.exe",str(n),str(mode),"cycle" if cycle else "fixed",str(args.cycles)],
        stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,env=env)
    try:
        proc=psutil.Process(child.pid)
        for step in (frames if cycle else [0,1,6,30,60]):
            frame,checksum=map(int,child.stdout.readline().split())
            assert frame==step
            m=proc.memory_info()
            rows.append((n,mode,run,frame,checksum,m.private,m.rss))
            child.stdin.write(chr(10))
            child.stdin.flush()
        assert child.wait(timeout=5)==0
    finally:
        if child.poll() is None:
            child.kill()
            child.wait()
for run in range(2 if cycle else 4):
    for count in (counts if cycle else (0,100,400)):
        for mode in ([0,1] if run%2==0 else [1,0]):
            measure(count,mode,run)
target=".local/icon-cycle-120.csv" if args.cycles==120 else ".local/icon-cycle.csv"
with open(target if cycle else ".local/icon-memory.csv","w",newline="",encoding="utf8") as f:
    w=csv.writer(f)
    w.writerow(["count","enhanced","run","frame","checksum","private","working_set"])
    w.writerows(rows)
if cycle:
    for count in counts:
        for frame in frames:
            checks=[r[4] for r in rows if r[0]==count and r[3]==frame]
            assert len(checks)==4 and (checks==[0]*4 if frame%2==0 else len(set(checks))==2)
        for mode in (0,1):
            for run in (0,1):
                trace=[r[5]//1024 for r in rows if r[:3]==(count,mode,run)]
                steps=[1,10,20,30]+([60,90,120] if args.cycles==120 else [])
                print(count,mode,run,"KiB initial",trace[0],"shown/empty",{i:trace[2*i-1:2*i+1] for i in steps},flush=True)
    raise SystemExit(0)
for count in (0,100,400):
    if count:
        for frame in (0,1,6,30,60):
            assert len({r[4] for r in rows if r[0]==count and r[3]==frame})==2
    for mode in (0,1):
        for field in (5,6):
            values=[round(statistics.median(r[field] for r in rows if r[0]==count and r[1]==mode and r[3]==step)/1024) for step in (0,1,6,30,60)]
            print(count,mode,["private","working_set"][field-5],"KiB",values)
