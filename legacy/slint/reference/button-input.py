from pathlib import Path
import csv,json,sys
from PIL import Image,ImageChops,ImageStat

assert sys.argv[3:] in ([],['--cycle'])
cycle="--cycle" in sys.argv
dpi=int(sys.argv[2]) if len(sys.argv)>2 else 100
assert dpi in (100,125,150)
root=Path(__file__).resolve().parents[1]/'.local'/('button-input-cycle' if cycle else 'button-input' if dpi==100 else f'button-input-{dpi}')
profile=sys.argv[1]
assert profile in ('text-lcd','text-control')
out=root.parent/profile/root.name
cases=json.loads((root/'tests.json').read_text(encoding='utf8'))
assert [case['id'] for case in cases]==list(range(18 if cycle else 24))
assert {(c['mode'],c['scheme'],c['size']) for c in (cases if cycle else cases[6:])}=={
    (m,t,s) for m in (6,7) for t in range(3) for s in range(3)}
if not cycle:assert [(c['mode'],c['scheme'],c['size']) for c in cases[:6]]==[(m,0,1) for m in range(6)]
rows=[]
for case in cases:
    n=case['id']
    w,h=[(64,24),(96,32),(96,40)][case['size']]
    assert case['boxes']==[[x,(80-h)//2,w,h] for x in (16,132,248)]
    assert len(case['steps'])==(17 if cycle else 18 if n>=6 else 26)
    if cycle:
        assert [s['percent'] for s in case['steps']]==[100,125,125,150,150,100,100,150,150,150,125,125,100,100,100,125,100]
        for i,step in enumerate(case['steps']):
            count=sum(i>=j for j in (4,6,8,14))
            toggle=case['mode']==7
            trace=('A0T1A1T0'*2)[:4*count] if toggle else 'A'*count
            assert step['state']==f'{int(i in (11,12))}/{int(i in (2,3))}/{count%2 if toggle else 0}/{trace}'
    elif n>=6:
        states=[step['state'].split('/') for step in case['steps']]
        assert [int(s[0]) for s in states]==[0]*6+[-1]*5+[0]*3+[-1]*2+[0]*2
        for i,(_,pressed,checked,trace) in enumerate(states):
            count=sum(i>=j for j in (1,11,12,16,17))
            assert pressed=='0' and int(checked)==(count%2 if case['mode']==7 else 0)
            assert trace==('A'*count if case['mode']==6 else ('A0T1A1T0'*3)[:4*count])
    for i,step in enumerate(case['steps']):
        a=Image.open(root/f'react-{n}-{i}.png').convert('RGB')
        b=Image.open(out/f'native-{n}-{i}.png').convert('RGB')
        percent=step['percent'] if cycle else dpi
        assert a.size==b.size==(360*percent//100,80*percent//100),(n,i,a.size,b.size)
        diff=ImageChops.difference(a,b)
        for name,(x,y,w,h) in zip(('Save','Skip','Next'),case['boxes'],strict=True):
            mae=sum(ImageStat.Stat(diff.crop(tuple(v*percent//100 for v in (x,y,x+w,y+h)))).mean)/3
            rows.append([case['mode'],case['scheme'],case['size'],n,i,percent,step['key'],name,mae])
with (out/'scores.csv').open('w',newline='',encoding='utf8') as f:
    writer=csv.writer(f)
    writer.writerow(['mode','scheme','size','case','step','dpi','action','button','mae'])
    writer.writerows(rows)
print(len(rows),sum(r[-1]>=10 for r in rows),sorted(rows,key=lambda r:-r[-1])[:4])
assert len(rows)==(918 if cycle else 1440) and all(r[-1]<10 for r in rows)
