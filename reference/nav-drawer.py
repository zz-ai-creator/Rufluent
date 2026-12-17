import json,csv
from pathlib import Path
import numpy as np
from PIL import Image
root=Path(__file__).resolve().parents[1]/'.local/nav-drawer'
proof=Image.new('RGB',(1920,800),'white')
scores=[]
for case in json.loads((root/'tests.json').read_text(encoding="utf-8")):
    i=case['id']
    for step in case['steps']:
        frame=step.get('frame')
        if not frame: continue
        images=[Image.open(root/f'{engine}-{i}-{frame}.png').convert('RGB') for engine in ['react','native']]
        assert images[0].size==images[1].size,(i,images[1].size)
        for k,im in enumerate(images):
            if i in (0,7,10,13) and frame==('edit' if i in (0,10) else 'help'):
                proof.paste(im,(960*((0,7,10,13).index(i)%2)+480*k,400*((0,7,10,13).index(i)//2)))
        diff=np.abs(np.array(images[0],float)-np.array(images[1],float))
        scores.append([i,frame,"window",round(float(diff.mean()),3)])
        for index,(name,x,y,w,h,*_) in enumerate(step['boxes']):
            x,y,w,h=map(round,(x,y,w,h))
            scores.append([i,frame,name,round(float(diff[y:y+h,x:x+w].mean()),3)])
            if name==step['current'] and name!='Help':
                left=x+w if case['rtl'] else x-8
                scores.append([i,frame,'indicator',round(float(diff[y:y+h,left:left+8].mean()),3)])
            if name in ['Home','Saved','Edit']:
                left=x+w-30 if case['rtl'] else x+10
                top=y+(h-20)//2
                scores.append([i,frame,name+'-icon',round(float(diff[top:top+20,left:left+20].mean()),3)])
            if name=='Drawer':
                edge=x if case['rtl']!=case['end'] else x+w-1
                scores.append([i,frame,'edge',round(float(diff[:,edge].mean()),3)])
assert len(scores)==16*(8*13+7+1+9)
proof.save(root/'proof.png')
with (root/'scores.csv').open('w',newline='',encoding="utf-8") as f:
    w=csv.writer(f)
    w.writerow(['case','frame','nav-drawer','mae'])
    w.writerows(scores)
print(len(scores),sorted(scores,key=lambda s:-s[-1])[:6],sum(s[-1]>=10 for s in scores))
assert max(s[-1] for s in scores)<10
