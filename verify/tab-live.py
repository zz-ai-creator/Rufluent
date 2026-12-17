from pathlib import Path
import os,statistics,subprocess,sys,csv,math
root=Path(__file__).resolve().parents[1]
os.chdir(root)
out=root/'.local/tab-live'
out.mkdir(exist_ok=True)
env=dict(os.environ,SLINT_SCALE_FACTOR='1',SLINT_STYLE='fluent',SLINT_BACKEND='winit-skia-software',
         RUFLUENT_BACKGROUND_TEST='1',RUFLUENT_LCD='rgb')
env.pop('SLINT_SLOW_ANIMATIONS',None)
def prepare(*args):
    subprocess.run([sys.executable,'-I','tools/windows-lcd.py',*args],check=True,env=env)
try:
    prepare('--tab-trace')
    subprocess.run(['cargo','build','--locked','--bin','tab-live','--manifest-path',
                    'verify/text-lcd/Cargo.toml','--target-dir','.local/text-cargo'],check=True,env=env,timeout=160)
    for mode in ['hl','hr','vl','vr']:
        result=subprocess.run(['.local/text-cargo/debug/tab-live.exe'],text=True,encoding='utf8',
            capture_output=True,env=dict(env,RUFLUENT_TAB_TRACE=mode),timeout=10)
        if result.returncode:raise RuntimeError(result.stderr)
        (out/(mode+'.csv')).write_text(result.stdout,encoding='utf8')
finally:
    prepare()

for mode in ['hl','hr','vl','vr']:
    frames=[]
    groups=[]
    steps=[]
    with (out/(mode+'.csv')).open(encoding='utf8') as f:
        for row in csv.reader(f):
            if row[0]=='step':
                groups.append(frames)
                frames=[]
                steps.append(row[1])
                if row[1]!='C' or len(steps)!=2:
                    pos,size=map(float,row[2:])
                    inset=8 if mode[0]=='v' else 12
                    _,left,right,*_=groups[-1][-1]
                    assert abs(left-(32+pos+inset))<=1.5 and abs(right+1-(32+pos+size-inset))<=1.5,(mode,row,left,right)
            else:
                assert row[0]=='frame'
                frames.append(tuple(map(int,row[1:])))
    assert steps==['B','C','A','B','C','']
    moving=groups[1:]
    values=[frame for group in moving for frame in group]
    intervals=[(b[0]-a[0])/1000 for group in moving for a,b in zip(group,group[1:])]
    reuse=sum(age>0 and dirty for _,_,_,_,_,age,dirty in values)
    bad=[f for f in values if f[1]<0 or f[3] or f[4]]
    print(mode,len(values),'frames',reuse,'reused with partial damage',len(bad),'invalid',
          'median/p95/max ms',statistics.median(intervals),sorted(intervals)[math.ceil(.95*len(intervals))-1],max(intervals))
    assert not bad,(mode,bad[:4])
    assert all(0<f[1]<=f[2]<(399 if mode[0]=='v' else 599) for f in values)
    for group in moving:
        for axis in (1,2):
            # A single CSS easing segment cannot reverse either endpoint.
            travel=sum(abs(a[axis]-b[axis]) for a,b in zip(group,group[1:]))
            assert travel==abs(group[-1][axis]-group[0][axis]),(mode,axis,group)

    assert reuse>0 and all(len({f[1:3] for f in g})>=3 for g in moving)
