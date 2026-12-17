from pathlib import Path
import csv,json,sys
from PIL import Image
import numpy as np

suite=sys.argv[2] if len(sys.argv)>2 else 'button-focus'
assert suite in ('button-focus','button-icon-focus')
root=Path(__file__).resolve().parents[1]/'.local'/suite
profile=sys.argv[1]
assert profile in ('text-lcd','text-control')
out=root.parent/profile/root.name
cases=json.loads((root/'tests.json').read_text(encoding='utf8'))
assert sorted(c['id'] for c in cases)==list(range(9))
rows=[]
proof=Image.new('RGB',(144*10,56*9))
for c in cases:
    n=c['id']
    assert len(c['steps'])==45
    for i,s in enumerate(c['steps']):
        assert s['index']==i and s['key']=='Tab'
        a=Image.open(root/f'react-{n}-{i}.png').convert('RGB')
        b=Image.open(out/f'native-{n}-{i}.png').convert('RGB')
        assert a.size==(144,56) and b.size==(720,504)
        left,top=i%5*144,i//5*56
        b=b.crop((left,top,left+144,top+56))
        if n==7:
            proof.paste(a,(i%5*288,top))
            proof.paste(b,(i%5*288+144,top))
        x,y,w,h=s['box']
        if suite=='button-icon-focus':
            side=(24,32,40)[i//5%3]
            assert (x,y,w,h)==((144-side)/2,(56-side)/2,side,side)
        assert x>=0 and y>=0 and x+w<=144 and y+h<=56
        diff=np.abs(np.asarray(a,float)-np.asarray(b,float))
        region=diff[round(y):round(y+h),round(x):round(x+w)]
        for part,mae in [('cell',diff.mean()),('button',region.mean()),('content',region[4:-4,4:-4].mean())]:
            rows.append([n,i,['rounded','square','circular'][i//15],['small','medium','large'][i//5%3],
                         ['secondary','primary','outline','subtle','transparent'][i%5],part,float(mae)])
proof.save(out/'studio.png')
with (out/'scores.csv').open('w',newline='',encoding='utf8') as f:
    writer=csv.writer(f)
    writer.writerow(['scheme','index','shape','size','appearance','part','mae'])
    writer.writerows(rows)
print(len(rows),sum(r[-1]>=10 for r in rows),sorted(rows,key=lambda r:-r[-1])[:4])
assert len(rows)==1215 and all(r[-1]<10 for r in rows)
