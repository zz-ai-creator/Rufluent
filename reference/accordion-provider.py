from pathlib import Path
import json,csv
import numpy as np
from PIL import Image
root=Path(__file__).resolve().parents[1]/'.local/accordion'
proof=Image.new('RGB',(800,1040))
scores=[]
frames=[]
standard_scores=[]
for case in json.loads((root/'tests.json').read_text(encoding="utf-8")):
    i=case['id']
    for state,boxes in case['frames'].items():
        images=[Image.open(root/f'{e}-{i}-{state}.png').convert('RGB') for e in ('react','accordion-provider')]
        standard=Image.open(root/f'accordion-{i}-{state}.png').convert('RGB')
        frames.append([i,state,int(np.any(np.asarray(standard)!=np.asarray(images[1]),axis=2).sum())])
        original=np.abs(np.array(images[0],float)-np.array(standard,float))
        if state=='expanded' and i in [0,1,6,7]:
            for k,image in enumerate(images):
                proof.paste(image.crop((0,0,400,260)),(400*k,260*[0,1,6,7].index(i)))
        diff=np.abs(np.array(images[0],float)-np.array(images[1],float))
        for n,(name,x,y,w,h) in enumerate(boxes):
            if name.endswith('expandIcon') and w>28:
                if not case['rtl']:x=x+w-28
                w=28
            if name.endswith('button') or name.endswith('Panel'):
                if case['rtl']:x+=w-144
                w=144
            standard_scores.append(float(original[round(y):round(y+h),round(x):round(x+w)].mean()))
            scores.append([i,state,n,name,round(float(diff[round(y):round(y+h),round(x):round(x+w)].mean()),3)])
proof.save(root/'provider-proof.png')
with (root/'provider-scores.csv').open('w',newline='',encoding="utf-8") as f:
    w=csv.writer(f)
    w.writerow(['case','frame','index','element','mae'])
    w.writerows(scores)
print(len(scores),sorted(scores,key=lambda s:-s[-1])[:5],sum(s[-1]>=10 for s in scores))
with (root/'provider-frames.csv').open('w',newline='',encoding="utf-8") as f:
    w=csv.writer(f);w.writerow(['case','frame','different_pixels']);w.writerows(frames)
print('standard',len(standard_scores),max(standard_scores),'residual',[x for x in frames if x[-1]])
assert len(frames)==40 and max(s[-1] for s in scores)<10 and max(standard_scores)<10
assert not any(x[-1] for x in frames)
