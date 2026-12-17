import json,csv
from pathlib import Path
import numpy as np
from PIL import Image
root=Path(__file__).resolve().parents[1]/'.local/tab-icons'
proof=Image.new('RGB',(1200,1280),'white')
scores=[]
for case in json.loads((root/'tests.json').read_text(encoding="utf-8")):
    i=case['id']
    for frame in ['base','selected']+[f'{k}{j}' for j in (0,6,10,14) for k in ('hover','press')]:
        images=[Image.open(root/f'{engine}-{i}-{frame}.png').convert('RGB') for engine in ['react','native']]
        assert images[0].size==images[1].size,(i,images[1].size)
        for k,im in enumerate(images):
            if i in (0,5,19,22) and frame=='press6':
                proof.paste(im,(600*k,320*(0,5,19,22).index(i)))
        diff=np.abs(np.array(images[0],float)-np.array(images[1],float))
        for index,(name,x,y,w,h,*_) in enumerate(case['boxes']):
            if frame not in ("base","selected") and str(index)!=frame[5:]:continue
            x,y,w,h=map(round,(x,y,w,h))
            scores.append([i,frame,(name or 'Empty')+'-'+str(index//4),round(float(diff[y:y+h,x:x+w].mean()),3)])
proof.save(root/'proof.png')
with (root/'scores.csv').open('w',newline='',encoding="utf-8") as f:
    w=csv.writer(f)
    w.writerow(['case','frame','tab-icons','mae'])
    w.writerows(scores)
print(len(scores),sorted(scores,key=lambda s:-s[-1])[:6],sum(s[-1]>=10 for s in scores))
assert max(s[-1] for s in scores)<10
