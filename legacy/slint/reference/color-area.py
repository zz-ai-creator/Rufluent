import json,csv,sys
themes="--themes" in sys.argv
samples=(0,5,24,31) if themes else (0,3,4,7)
from pathlib import Path
import numpy as np
from PIL import Image
root=Path(__file__).resolve().parents[1]/('.local/color-themes' if themes else '.local/color-area')
proof=Image.new('RGB',(800,1760),'white')
scores=[]
for case in json.loads((root/'tests.json').read_text(encoding="utf-8")):
    i=case['id']
    for frame in ['base','final','tabbed','clicked','drag']:
        images=[Image.open(root/f'{engine}-{i}-{frame}.png').convert('RGB') for engine in ['react','native']]
        assert images[0].size==images[1].size,(i,images[1].size)
        for k,im in enumerate(images):
            if i in samples and frame=='final':
                proof.paste(im,(400*k,440*samples.index(i)))
        diff=np.abs(np.array(images[0],float)-np.array(images[1],float))
        for name,x,y,w,h in case['boxes']:
            if name=='Saturation':
                for corner,i0,j0 in [('tl',x,y),('tr',x+w-16,y),('bl',x,y+h-16),('br',x+w-16,y+h-16)]:
                    scores.append([i,frame,corner,round(float(diff[j0:j0+16,i0:i0+16].mean()),3)])
            x,y,w,h=x-12,y-12,w+24,h+24
            scores.append([i,frame,name+'-rail',round(float(diff[y:y+h,x:x+w].mean()),3)])
        for name,x,y,w,h in case['thumbs'][frame]:
            scores.append([i,frame,name+'-thumb',round(float(diff[y:y+h,x:x+w].mean()),3)])
proof.save(root/'proof.png')
with (root/'scores.csv').open('w',newline='',encoding="utf-8") as f:
    w=csv.writer(f)
    w.writerow(['case','frame','color-area','mae'])
    w.writerows(scores)
print(len(scores),sorted(scores,key=lambda s:-s[-1])[:6],sum(s[-1]>=10 for s in scores))
if themes: assert len(scores)==1800
assert max(s[-1] for s in scores)<10
