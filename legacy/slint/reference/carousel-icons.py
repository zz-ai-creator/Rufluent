from pathlib import Path
import csv,json,sys
from PIL import Image,ImageChops,ImageStat

root=Path(__file__).resolve().parents[1]/'.local/carousel-icons'
profile=sys.argv[1]
assert profile in ('text-lcd','text-control')
out=root.parent/profile/root.name
cases=json.loads((root/'tests.json').read_text(encoding='utf8'))
assert sorted((c['scheme'],c['rtl']) for c in cases)==[(s,r) for s in range(9) for r in (False,True)]
rows=[]
for case in cases:
    n=case['id']
    assert n==2*case['scheme']+int(case['rtl'])
    assert len(case['steps'])==10
    for i,s in enumerate(case['steps']):
        a=Image.open(root/f'react-{n}-{i}.png').convert('RGB')
        b=Image.open(out/f'native-{n}-{i}.png').convert('RGB')
        assert a.size==b.size==(400,220)
        diff=ImageChops.difference(a,b)
        for name in ('icon','box'):
            x,y,w,h=s[name]
            assert x>=0 and y>=0 and x+w<=400 and y+h<=220
            if name=='icon':assert w==h==20
            mae=sum(ImageStat.Stat(diff.crop(tuple(map(round,(x,y,x+w,y+h))))).mean)/3
            rows.append([n,i,s['key'],s['pressed'],name,mae])
with (out/'scores.csv').open('w',newline='',encoding='utf8') as f:
    writer=csv.writer(f)
    writer.writerow(['case','step','action','playing','part','mae'])
    writer.writerows(rows)
print(len(rows),sum(r[-1]>=10 for r in rows),sorted(rows,key=lambda r:-r[-1])[:5])
assert len(rows)==360 and all(r[-1]<10 for r in rows)
