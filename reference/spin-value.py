from pathlib import Path
import json,csv
import numpy as np
from PIL import Image
root=Path(__file__).resolve().parents[1]/'.local/spin-value'
proof=Image.new('RGB',(840,504))
scores=[]
for case in json.loads((root/'tests.json').read_text(encoding="utf-8")):
    i=case['id']
    for state in ('base','final'):
        images=[Image.open(root/f'{e}-{i}-{state}.png').convert('RGB') for e in ('react','native')]
        if (i,state) in [(0,'base'),(3,'final')]:
            for k,image in enumerate(images):
                proof.paste(image,(420*k,252*(i//3)))
        diff=np.abs(np.array(images[0],float)-np.array(images[1],float))
        for n in range(8):
            x=20+n%2*210
            y=20+n//2*56
            start=x+(124 if case['rtl'] else 8)
            scores.append([i,state,n,'glyphs',round(float(diff[y+5:y+27,start:start+46].mean()),3)])
            for name,left,right in [('text',24 if case['rtl'] else 0,178 if case['rtl'] else 154),('buttons',0 if case['rtl'] else 154,24 if case['rtl'] else 178)]:
                scores.append([i,state,n,name,round(float(diff[y:y+32,x+left:x+right].mean()),3)])
proof.save(root/'proof.png')
with (root/'scores.csv').open('w',newline='',encoding="utf-8") as f:
    w=csv.writer(f)
    w.writerow(['case','frame','index','element','mae'])
    w.writerows(scores)
for name in sorted(set(s[3] for s in scores)):
    group=[s for s in scores if s[3]==name]
    print(len(group),max(group,key=lambda s:s[-1]),sum(s[-1]>=10 for s in group))
assert max(s[-1] for s in scores)<10
