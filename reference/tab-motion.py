import csv,json
from pathlib import Path
from PIL import Image
import numpy as np

root=Path(__file__).resolve().parents[1]/'.local/tab-icons'
rows=[]
for case in json.loads((root/'tests.json').read_text(encoding="utf-8")):
    i=case['id']
    assert case['transition']==['0.3s','cubic-bezier(0.1, 0.9, 0.2, 1)'],case
    _,x,y,w,h=case['boxes'][0]
    positions=[]
    for frame in ['base','moving','selected']:
        a=np.asarray(Image.open(root/f'native-{i}-{frame}.png').convert('RGB'),dtype=int)
        side=x+w-3 if case['rtl'] else x
        strip=a[:,side:side+3] if case['vertical'] else a[y+h-2:y+h]
        # Only the active indicator has a blue chroma in this strip.
        pixels=np.where(strip[:,:,2]-strip[:,:,0]>65)[0 if case['vertical'] else 1]
        assert len(pixels)>0,(i,frame)
        positions.append(round(float(pixels.mean()),3))
    start,mid,end=positions
    fraction=(mid-start)/(end-start)
    assert -0.01 <= fraction <= 1.01,(i,positions)
    rows.append([i,case['vertical'],case['rtl'],*positions,round(fraction,4)])
with (root/'motion.csv').open('w',newline='',encoding="utf-8") as f:
    writer=csv.writer(f)
    writer.writerow(['case','vertical','rtl','start','sample','end','fraction'])
    writer.writerows(rows)
print('Intermediate positions observed',sum(0 < r[-1] < 1 for r in rows),'of',len(rows))
for vertical in [True,False]:
    for rtl in [True,False]:
        assert any(r[1]==vertical and r[2]==rtl and 0 < r[-1] < 1 for r in rows),(vertical,rtl)
