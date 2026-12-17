import json, csv, sys
themes="--themes" in sys.argv
count=9 if themes else 2
from pathlib import Path
import numpy as np
from PIL import Image
root=Path(__file__).resolve().parents[1]/('.local/overflow-themes' if themes else '.local/overflow-long')
scores=[]
proof=Image.new('RGB',(1120,250*count))
for case in json.loads((root/'tests.json').read_text(encoding="utf-8")):
    i=case['id']
    def read(name,engine='native'):
        return Image.open(root/f'{engine}-{i}-{name}.png').convert('RGB')
    assert len(case['rows'])==len(case['menuBoxes'])>5
    for state in ('base','wide','end','return'):
        images=[read(state,e) for e in ('react','native')]
        diff=np.abs(np.array(images[0],float)-np.array(images[1],float))
        if state=='end':
            assert case['focus']==case['picked']==case['rows'][-1]
            for k,im in enumerate(images):
                proof.paste(im.crop((0,0,560,250)),(560*k,250*i))
            for j,name in enumerate(case['rows'][-5:]):
                x,y,w,h=case['menuBoxes'][j-5]
                scores.append([i,state,name,round(float(diff[max(52,y):y+h,x:x+w].mean()),3)])
        else:
            for label,x,w in case['base' if state=='return' else state]:
                scores.append([i,state,label,round(float(diff[20:52,16+x:16+x+w].mean()),3)])
    home,wheel,end=[np.array(read(s),float) for s in ('home','wheel','end')]
    x,y,w,h=case['menuBoxes'][-1]
    assert np.abs(home[61:213,x:x+w]-wheel[61:213,x:x+w]).mean()>2
    for x,y,w,h in case['menuBoxes'][-5:]:
        band=np.s_[max(58,y+6):y+h-6,x+6:x+w-18]
        assert np.array_equal(wheel[band],end[band]), (i,x,y)
assert set(r[0] for r in scores)==set(range(count))
assert len(scores)==16*count
with (root/'scores.csv').open('w',newline='',encoding="utf-8") as f:
    w=csv.writer(f)
    w.writerow(['case','frame','item','mae'])
    w.writerows(scores)
proof.save(root/'proof.png')
print(sorted(scores,key=lambda s:-s[-1])[:6])
assert max(s[-1] for s in scores)<10
