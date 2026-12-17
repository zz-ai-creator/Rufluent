from pathlib import Path
import json,os,psutil,statistics,subprocess,time
from ctypes import WinDLL,byref,c_ulong
from ctypes.wintypes import HWND
root=Path(__file__).resolve().parents[1]
dest=root/'.local/toolbar-live'
dest.mkdir(exist_ok=True)
user=WinDLL('user32')
user.GetForegroundWindow.restype=HWND
assert os.environ['RUFLUENT_BACKGROUND_TEST']=='1'
def run(mode,n):
    exe=root/'.local/text-cargo/debug/toolbar-live.exe'
    with subprocess.Popen([exe,mode],stdout=subprocess.PIPE,text=True) as child:
        proc=psutil.Process(child.pid)
        phase='warmup'
        traces=[]
        samples=[]
        next_sample=0
        stats={}
        try:
            for line in child.stdout:
                row=line.strip().split(',')
                if row[0]=='frame':
                    t=int(row[1])
                    traces.append((phase,t,int(row[2])))
                    if phase=='active' and t>=next_sample:
                        mem=proc.memory_info()
                        samples.append((t,mem.private,mem.rss))
                        next_sample=t+75000
                    continue
                phase=row[0]
                if phase not in ('active','settle','idle','done'):continue
                pid=c_ulong()
                user.GetWindowThreadProcessId(HWND(user.GetForegroundWindow()),byref(pid))
                assert pid.value!=child.pid
                cpu=proc.cpu_times()
                m=proc.memory_info()
                stats[phase]=[time.perf_counter(),cpu.user+cpu.system,m.private,m.rss]
            child.wait(timeout=4)
            assert child.returncode==0
        finally:
            if child.poll() is None:child.kill()
    (dest/f'{n}-{mode}.json').write_text(json.dumps(dict(stats=stats,traces=traces,samples=samples)),encoding='utf8')
    points=[(t,c) for p,t,c in traces if p=='active']
    gaps=[(b[0]-a[0])/1000 for a,b in zip(points,points[1:])]
    first,end,idle=[stats[k] for k in ('active','settle','idle')]
    seconds=end[0]-first[0]
    done=stats['done']
    assert len(samples)>=30 and done[0]-idle[0]>=1.1
    result=dict(mode=mode,seconds=round(seconds,3),frames=len(points),
        per_second=round(len(points)/seconds,2),colors=len(set(c for t,c in points)),
        p95_ms=round(statistics.quantiles(gaps,n=20)[18],2),
        cpu_one_core=round((end[1]-first[1])*100/seconds,2),
        idle_cpu_one_core=round((done[1]-idle[1])*100/(done[0]-idle[0]),2),
        sampled_peak_private_mib=round(max(s[1] for s in samples)/2**20,3),
        sampled_peak_rss_mib=round(max(s[2] for s in samples)/2**20,3),
        private_mib=round(idle[2]/2**20,3),rss_mib=round(idle[3]/2**20,3),
        private_delta_mib=round((idle[2]-first[2])/2**20,3),
        idle_frames=sum(p=='idle' for p,t,c in traces))
    print(result,flush=True)
    return result
results=[run(mode,n) for n,mode in enumerate(('normal','reduced','reduced','normal'))]
(dest/'results.json').write_text(json.dumps(results,indent=2),encoding='utf8')
assert all(r['frames']>=40 and r['idle_frames']==0 for r in results)
assert min(r['colors'] for r in results if r['mode']=='normal')>max(r['colors'] for r in results if r['mode']=='reduced')
