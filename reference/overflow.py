from pathlib import Path
from PIL import Image
import numpy as np
import json,csv
root=Path(__file__).resolve().parents[1]/'.local/overflow'
scores=[]
proof=Image.new('RGB',(480,8*60))
for case in json.loads((root/'tests.json').read_text(encoding="utf-8")):
    i=case['id']
    for n,step in list(enumerate(case['steps']))+[('swap',dict(extent=193,labels=case['swapped']))]:
        images=[Image.open(root/f'{e}-{i}-{n}.png').convert('RGB') for e in ('react','native')]
        diff=np.abs(np.array(images[0],float)-np.array(images[1],float))
        region=diff[20:240,20:52] if case['vertical'] else diff[20:52,0:240]
        if case['vertical']:region=region.T
        peak=max(region[:,k:k+8].mean() for k in range(0,region.shape[1],8))
        scores.append([i,n,step['extent'],step['labels'],round(float(region.mean()),3),round(float(peak),3)])
        if i in (0,2) and n in (0,2,5,6):
            for k,im in enumerate(images):
                proof.paste(im.crop((0,6,240,66)),(240*k,60*((0,2,5,6).index(n)+2*i)))
proof.save(root/'proof.png')
with (root/'scores.csv').open('w',newline='',encoding="utf-8") as f:
    w=csv.writer(f)
    w.writerow(['case','step','extent','labels','mae','peak8'])
    w.writerows(scores)
print(len(scores),sorted(scores,key=lambda s:-s[-1])[:4])
assert max(s[-1] for s in scores)<10
