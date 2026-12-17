import json,csv
from pathlib import Path
import numpy as np
from PIL import Image
import sys
root=Path(__file__).resolve().parents[1]/('.local/swatch-provider' if '--provider' in sys.argv else '.local/swatch-grid')
proof=Image.new('RGB',(960,960),'white')
scores=[]
for case in json.loads((root/'tests.json').read_text(encoding="utf-8")):
    i=case['id']
    for frame in ['base','final','clicked']:
        if i>=16 and frame!='base':continue
        images=[Image.open(root/f'{engine}-{i}-{frame}.png').convert('RGB') for engine in ['react','native']]
        assert images[0].size==images[1].size,(i,images[1].size)
        for k,im in enumerate(images):
            if i in (0,5,10,15) and frame=='final':
                proof.paste(im,(480*k,240*(0,5,10,15).index(i)))
        diff=np.abs(np.array(images[0],float)-np.array(images[1],float))
        for index,(name,x,y,w,h) in enumerate(case['boxes']):
            scores.append([i,frame,(name or 'Empty')+'-'+str(index//4),round(float(diff[y:y+h,x:x+w].mean()),3)])
proof.save(root/'proof.png')
with (root/'scores.csv').open('w',newline='',encoding="utf-8") as f:
    w=csv.writer(f)
    w.writerow(['case','frame','swatch','mae'])
    w.writerows(scores)
print(len(scores),sorted(scores,key=lambda s:-s[-1])[:6],sum(s[-1]>=10 for s in scores))
assert max(s[-1] for s in scores)<10
