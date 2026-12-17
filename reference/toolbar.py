import json,csv
from pathlib import Path
import numpy as np
from PIL import Image
root=Path(__file__).resolve().parents[1]/'.local/toolbar'
proof=Image.new('RGB',(960,1000),'white')
scores=[]
for case in json.loads((root/'tests.json').read_text(encoding="utf-8")):
    i=case['id']
    for frame in ['base','final','clicked']:
        images=[Image.open(root/f'{engine}-{i}-{frame}.png').convert('RGB') for engine in ['react','native']]
        assert images[0].size==images[1].size,(i,images[1].size)
        for k,im in enumerate(images):
            if i in (0,1,2,18,19,20) and frame=='base':
                proof.paste(im,(480*k,(i%3+3*(i//18))*100))
            if i in (3,4,5) and frame=='final':
                proof.paste(im,(480*k+160*(i%3),600))
        diff=np.abs(np.array(images[0],float)-np.array(images[1],float))
        for name,x,y,w,h in case['boxes']:
            scores.append([i,frame,name,round(float(diff[y:y+h,x:x+w].mean()),3)])
proof.save(root/'proof.png')
with (root/'scores.csv').open('w',newline='',encoding="utf-8") as f:
    w=csv.writer(f)
    w.writerow(['case','frame','tool','mae'])
    w.writerows(scores)
print(len(scores),sorted(scores,key=lambda s:-s[-1])[:6],sum(s[-1]>=10 for s in scores))
assert max(s[-1] for s in scores)<10
