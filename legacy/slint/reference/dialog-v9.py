import json,csv
from pathlib import Path
import numpy as np
from PIL import Image
root=Path(__file__).resolve().parents[1]/'.local/dialog-v9'
proof=Image.new('RGB',(1520,1680),'white')
scores=[]
for case in json.loads((root/'tests.json').read_text(encoding="utf-8")):
    i=case['id']
    for step in case['steps']:
        frame=step.get('frame')
        if not frame: continue
        images=[Image.open(root/f'{engine}-{i}-{frame}.png').convert('RGB') for engine in ['react','native']]
        assert images[0].size==images[1].size,(i,images[1].size)
        for k,im in enumerate(images):
            if i in (0,5,14,22) and frame=='base':
                proof.paste(im,(760*k,420*(0,5,14,22).index(i)))
        diff=np.abs(np.array(images[0],float)-np.array(images[1],float))
        scores.append([i,frame,"window",round(float(diff.mean()),3)])
        for index,(name,x,y,w,h,*_) in enumerate(step['boxes']):
            x,y,w,h=map(round,(x,y,w,h))
            scores.append([i,frame,name,round(float(diff[y:y+h,x:x+w].mean()),3)])
            if name.startswith('Your changes'):
                start=x+w-284 if case['rtl'] else x
                scores.append([i,frame,'body-text',round(float(diff[y:y+h,start:start+284].mean()),3)])
assert len(scores)==648
proof.save(root/'proof.png')
with (root/'scores.csv').open('w',newline='',encoding="utf-8") as f:
    w=csv.writer(f)
    w.writerow(['case','frame','dialog-v9','mae'])
    w.writerows(scores)
print(len(scores),sorted(scores,key=lambda s:-s[-1])[:6],sum(s[-1]>=10 for s in scores))
assert max(s[-1] for s in scores)<10
