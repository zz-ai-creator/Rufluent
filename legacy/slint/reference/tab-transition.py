from pathlib import Path
import csv,json
import numpy as np
from PIL import Image

directory=Path(__file__).resolve().parents[1]/'.local/tab-transition'
rows=json.loads((directory/'motion.json').read_text(encoding='utf8'))
assert len(rows)==104

def bounds(rgb):
    # The three-pixel rail has two guard pixels on either side.
    blue=rgb[:,:,2]-rgb[:,:,0]>60
    assert not blue[:,[0,1,5,6]].any()
    assert blue[:,2:5].any(axis=0).all()
    pixels=np.flatnonzero(blue.any(axis=1))
    assert pixels.size>0 and np.all(np.diff(pixels)==1), 'missing or split indicator'
    return int(pixels[0]),int(pixels[-1])

scores=[]
for i,row in enumerate(rows):
    a=np.asarray(Image.open(directory/f'strip-{i}.png').convert('RGB'),dtype=float)
    if not row['vertical']:
        a=a.transpose(1,0,2)
    assert a.shape==((400 if row['vertical'] else 500),7,3)
    b=np.fromfile(directory/f'native-{i}.rgb',dtype=np.uint8).reshape(a.shape).astype(float)
    x,y=bounds(a)
    u,v=bounds(b)
    mae=float(np.abs(a-b)[min(x,u):max(y,v)+1,2:5].mean())
    scores.append([i,row['rtl'],row['vertical'],row['elapsed'],x,y,u,v,max(abs(x-u),abs(y-v)),mae])
with (directory/'pixels.csv').open('w',encoding='utf8',newline='') as f:
    writer=csv.writer(f)
    writer.writerow(['sample','rtl','vertical','ms','react_start','react_end','slint_start','slint_end','edge_error','mae'])
    writer.writerows(scores)
print(len(scores),'indicator strips, maximum edge error',max(r[-2] for r in scores),'px, maximum MAE',max(r[-1] for r in scores))
assert all(r[-2]<=1 and r[-1]<10 for r in scores)
