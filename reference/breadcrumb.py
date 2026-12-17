from pathlib import Path
import csv,json
import numpy as np
from PIL import Image
import sys
icons='--icons' in sys.argv
root=Path(__file__).resolve().parents[1]/('.local/breadcrumb-icons' if icons else '.local/breadcrumb-provider' if '--provider' in sys.argv else '.local/breadcrumb')
proof=Image.new('RGB',(960,1248))
scores=[]
for case in json.loads((root/'tests.json').read_text(encoding="utf-8")):
    i=case['id']
    frames=['base','focus']+[f'{state}{j}' for j in case.get('pointers',[]) for state in ('hover','down')]
    for frame in frames:
        if i>=4 and frame!='base':continue
        images=[Image.open(root/f'{engine}-{i}-{frame}.png').convert('RGB') for engine in ('react','native')]
        if frame=='focus':
            for k,image in enumerate(images):
                proof.paste(image,(480*k,312*i))
        if frame in ('hover0','down0','down3'):
            for k,image in enumerate(images):
                left=0 if i%2==0 else 320
                if frame=='down3': left=160
                proof.paste(image.crop((left,4,left+160,76)),(480*k+160*('hover0','down0','down3').index(frame),312*i+240))
        diff=np.abs(np.array(images[0],float)-np.array(images[1],float))
        for n,b in enumerate(case['boxes']):
            y=40+80*(n//(9 if icons else 7))
            h=12+4*(n//(9 if icons else 7))
            region=diff[y-h:y+h,round(b['x']):round(b['x']+b['w'])]
            scores.append([i,frame,n,round(float(region.mean()),3)])
proof.save(root/'proof.png')
with (root/'scores.csv').open('w',newline='',encoding="utf-8") as f:
    w=csv.writer(f)
    w.writerow(['case','frame','item','mae'])
    w.writerows(scores)
print(len(scores),sorted(scores,key=lambda s:-s[-1])[:6],sum(s[-1]>=10 for s in scores))
assert len(scores)==(1674 if icons else 798 if '--provider' in sys.argv else 504)
assert max(s[-1] for s in scores)<10
