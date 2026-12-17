from pathlib import Path
import json,csv,sys
themed="--themes" in sys.argv
import numpy as np
from PIL import Image
root=Path(__file__).resolve().parents[1]/'.local'/('spin-themes' if themed else 'spin')
proof=Image.new('RGB',(1408,896))
scores=[]
for case in json.loads((root/'tests.json').read_text(encoding="utf-8")):
    i=case['id']
    for state in ("base",) if themed else ('base','focus','hover','pressed','final','edited'):
        images=[Image.open(root/f'{e}-{i}-{state}.png').convert('RGB') for e in ('react','native')]
        if (i,state) in ([(12,'base'),(15,'base')] if themed else [(0,'focus'),(3,'final')]):
            for k,image in enumerate(images):
                proof.paste(image,(704*k,448*((i%12)//3)))
        diff=np.abs(np.array(images[0],float)-np.array(images[1],float))
        for n,boxes in enumerate(case['boxes']):
            for name,x,y,w,h in boxes:
                if name=='svg':continue
                scores.append([i,state,n,name,round(float(diff[round(y):round(y+h),round(x):round(x+w)].mean()),3)])
proof.save(root/'proof.png')
with (root/'scores.csv').open('w',newline='',encoding="utf-8") as f:
    w=csv.writer(f)
    w.writerow(['case','frame','index','element','mae'])
    w.writerows(scores)
for name in sorted(set(s[3] for s in scores)):
    group=[s for s in scores if s[3]==name]
    print(len(group),max(group,key=lambda s:s[-1]),sum(s[-1]>=10 for s in group))
if themed:assert len(scores)==2304
assert max(s[-1] for s in scores)<10
