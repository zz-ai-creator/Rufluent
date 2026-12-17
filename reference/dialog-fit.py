import json,csv
from pathlib import Path
import numpy as np
from PIL import Image
root=Path(__file__).resolve().parents[1]/'.local/dialog-fit'
proof=Image.new('RGB',(1360,1520),'white')
scores=[]
for case in json.loads((root/'tests.json').read_text(encoding="utf-8")):
    i=case['id']
    for step in case['steps']:
        frame=step.get('frame')
        if not frame: continue
        images=[Image.open(root/f'{engine}-{i}-{frame}.png').convert('RGB') for engine in ['react','native']]
        assert images[0].size==images[1].size,(i,images[1].size)
        for k,im in enumerate(images):
            if i in (0,5,6,31) and frame=='base':
                proof.paste(im,(680*k,[0,440,800,1100][(0,5,6,31).index(i)]))
        diff=np.abs(np.array(images[0],float)-np.array(images[1],float))
        for name,x,y,w,h,*_ in step['boxes']:
            x,y,w,h=[int(np.floor(a+.5)) for a in (x,y,w,h)]
            if name=='Text':
                x=x+w-100 if case['long'] and case['rtl'] else x
                w=100 if case['long'] else w
                _,_,cy,_,ch,*_=step['boxes'][2]
                h=min(y+h,cy+ch)-y
            crop=diff[max(0,y):max(0,y+int(h)),x:x+w]
            if crop.size:scores.append([i,frame,name,round(float(crop.mean()),3)])
proof.save(root/'proof.png')
with (root/'scores.csv').open('w',newline='',encoding="utf-8") as f:
    w=csv.writer(f)
    w.writerow(['case','frame','dialog-fit','mae'])
    w.writerows(scores)
print(len(scores),sorted(scores,key=lambda s:-s[-1])[:6],sum(s[-1]>=10 for s in scores))
assert len(scores)==352
assert max(s[-1] for s in scores)<10
