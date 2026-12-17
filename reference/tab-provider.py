import json,csv
from pathlib import Path
import numpy as np
from PIL import Image
root=Path(__file__).resolve().parents[1]/'.local/tabs'
proof=Image.new('RGB',(1200,1280),'white')
scores=[]
residual=[]
frames=[]
standard_scores=[]
for case in json.loads((root/'tests.json').read_text(encoding="utf-8")):
    i=case['id']
    for frame in ['base','final','clicked']:
        images=[Image.open(root/f'{engine}-{i}-{frame}.png').convert('RGB') for engine in ['react','tab-provider']]
        standard=Image.open(root/f'tabs-{i}-{frame}.png').convert('RGB')
        mask=np.any(np.asarray(images[1])!=np.asarray(standard),axis=2)
        frames.append([i,frame,int(mask.sum())])
        if mask.any(): residual.append((i,frame,int(mask.sum())))
        standard_diff=np.abs(np.array(images[0],float)-np.array(standard,float))
        assert images[0].size==images[1].size,(i,images[1].size)
        for k,im in enumerate(images):
            if i in (0,5,19,22) and frame=='final':
                proof.paste(im,(600*k,320*(0,5,19,22).index(i)))
        diff=np.abs(np.array(images[0],float)-np.array(images[1],float))
        for index,(name,x,y,w,h,*_) in enumerate(case['boxes']):
            x,y,w,h=map(round,(x,y,w,h))
            standard_scores.append(float(standard_diff[y:y+h,x:x+w].mean()))
            scores.append([i,frame,(name or 'Empty')+'-'+str(index//4),round(float(diff[y:y+h,x:x+w].mean()),3)])
assert len(frames)==72
with (root/'provider-frames.csv').open('w',newline='',encoding="utf-8") as f:
    writer=csv.writer(f)
    writer.writerow(['case','frame','different_pixels'])
    writer.writerows(frames)
proof.save(root/'provider-proof.png')
with (root/'provider-scores.csv').open('w',newline='',encoding="utf-8") as f:
    w=csv.writer(f)
    w.writerow(['case','frame','tabs','mae'])
    w.writerows(scores)
print(len(scores),sorted(scores,key=lambda s:-s[-1])[:6],sum(s[-1]>=10 for s in scores))
print('standard',len(standard_scores),max(standard_scores),'non-identical frames',residual)
assert len(scores)==1152 and max(s[-1] for s in scores)<10 and max(standard_scores)<10
assert not residual,residual
