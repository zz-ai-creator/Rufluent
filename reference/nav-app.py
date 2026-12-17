import json,csv
from pathlib import Path
import numpy as np
from PIL import Image
root=Path(__file__).resolve().parents[1]/'.local/nav-app'
proof=Image.new('RGB',(640,1280),'white')
scores=[]
for case in json.loads((root/'tests.json').read_text(encoding="utf-8")):
    i=case['id']
    for frame in ['base','focus','focus0','focus2','focus4','focus5','focus6']+[f'{k}{j}' for j in (0,1,2,4,5,6,7) for k in ('hover','press')]:
        images=[Image.open(root/f'{engine}-{i}-{frame}.png').convert('RGB') for engine in ['react','native']]
        assert images[0].size==images[1].size,(i,images[1].size)
        for k,im in enumerate(images):
            if i in (0,3,4,7) and frame=='hover0':
                proof.paste(im,(320*k,320*(0,3,4,7).index(i)))
        diff=np.abs(np.array(images[0],float)-np.array(images[1],float))
        for index,(name,x,y,w,h,*_) in enumerate(case['boxes']):
            if frame not in ("base","focus") and str(index)!=frame[5:]:continue
            x,y,w,h=map(round,(x,y,w,h))
            scores.append([i,frame,name,round(float(diff[y:y+h,x:x+w].mean()),3)])
            if index < 4:
                scores.append([i,frame,name+'-text',round(float(diff[y+8:y+h-8,x:x+w].mean()),3)])
assert len(scores)==8*(12*2+14+6+7)
proof.save(root/'proof.png')
with (root/'scores.csv').open('w',newline='',encoding="utf-8") as f:
    w=csv.writer(f)
    w.writerow(['case','frame','nav-app','mae'])
    w.writerows(scores)
print(len(scores),sorted(scores,key=lambda s:-s[-1])[:6],sum(s[-1]>=10 for s in scores))
assert max(s[-1] for s in scores)<10
