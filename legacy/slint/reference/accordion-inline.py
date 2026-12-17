from pathlib import Path
import json,csv,sys
dpi=int(sys.argv[1]) if len(sys.argv)>1 else 100
scale=dpi/100
width,height=3*dpi,4*dpi
import numpy as np
from PIL import Image
root=Path(__file__).resolve().parents[1]/'.local'/('accordion-inline' if dpi==100 else f'accordion-inline-{dpi}')
cases=json.loads((root/'tests.json').read_text(encoding="utf-8"))
assert [(c['scheme'],c['rtl']) for c in cases]==[(s,r) for s in (0,1,7,8) for r in (False,True)]
proof=Image.new('RGB',(2*width,height*len(cases)))
scores=[]
for case in cases:
    assert set(case['frames'])=={'base','middle','expanded','final','clicked'}
    assert len(case['steps'])==11 and len(case['pointer'])==4
    i=case['id']
    for state,boxes in case['frames'].items():
        images=[Image.open(root/f'{e}-{i}-{state}.png').convert('RGB') for e in ('react','native')]
        assert all(im.size==(width,height) for im in images),[im.size for im in images]
        if state=='expanded':
            for k,image in enumerate(images):
                proof.paste(image,(width*k,height*i))
        diff=np.abs(np.array(images[0],float)-np.array(images[1],float))
        for n,(name,x,y,w,h) in enumerate(boxes):
            if name.endswith('expandIcon') and w>28:
                if not case['rtl']:x=x+w-28
                w=28
            x,y,w,h=[v*scale for v in (x,y,w,h)]
            scores.append([i,state,n,name,round(float(diff[round(y):round(y+h),round(x):round(x+w)].mean()),3)])
proof.save(root/'proof.png')
with (root/'scores.csv').open('w',newline='',encoding="utf-8") as f:
    w=csv.writer(f)
    w.writerow(['case','frame','index','element','mae'])
    w.writerows(scores)
print(len(scores),sorted(scores,key=lambda s:-s[-1])[:5],sum(s[-1]>=10 for s in scores))
assert len(scores)==432
assert all(np.isfinite(s[-1]) for s in scores)
assert max(s[-1] for s in scores)<10
