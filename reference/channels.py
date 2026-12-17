import json,csv
from pathlib import Path
import numpy as np
from PIL import Image
root=Path(__file__).resolve().parents[1]/'.local/channels'
proof=Image.new('RGB',(800,1440),'white')
scores=[]
for case in json.loads((root/'tests.json').read_text(encoding="utf-8")):
    i=case['id']
    for frame in ['base','final','clicked','drag']:
        images=[Image.open(root/f'{engine}-{i}-{frame}.png').convert('RGB') for engine in ['react','native']]
        assert images[0].size==images[1].size,(i,images[1].size)
        for k,im in enumerate(images):
            if i in (0,5,10,15) and frame=='final':
                proof.paste(im,(400*k,360*(0,5,10,15).index(i)))
        diff=np.abs(np.array(images[0],float)-np.array(images[1],float))
        for name,x,y,w,h in case['boxes']:
            x,y,w,h=x-12,y-12,w+24,h+24
            scores.append([i,frame,name+'-rail',round(float(diff[y:y+h,x:x+w].mean()),3)])
        for name,x,y,w,h in case['thumbs'][frame]:
            scores.append([i,frame,name+'-thumb',round(float(diff[y:y+h,x:x+w].mean()),3)])
proof.save(root/'proof.png')
with (root/'scores.csv').open('w',newline='',encoding="utf-8") as f:
    w=csv.writer(f)
    w.writerow(['case','frame','channels','mae'])
    w.writerows(scores)
print(len(scores),sorted(scores,key=lambda s:-s[-1])[:6],sum(s[-1]>=10 for s in scores))
assert max(s[-1] for s in scores)<10
