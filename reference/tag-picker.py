from pathlib import Path
import json,csv,sys
scroll="--scroll" in sys.argv
from PIL import Image,ImageChops,ImageStat
d=Path(__file__).resolve().parents[1]/('.local/tag-picker-scroll' if scroll else '.local/tag-picker')
tests=json.loads((d/'tests.json').read_text(encoding="utf-8"))
assert len(tests)==6
scores=[]
proof=Image.new('RGB',(832,340*6))
for case in tests:
    i=case['id']
    assert len(case['steps'])==((15 if i==5 else 8) if scroll else (11 if i<4 else 8))
    for j,s in enumerate(case['steps']):
        a,b=[Image.open(d/f'{prefix}{i}-{j}.png').convert('RGB') for prefix in ('','native-')]
        assert a.size==b.size==(416,340)
        if j==([2,5,2,2,2,3] if scroll else [3,7,6,7,4,2])[i]:
            proof.paste(a,(0,i*340));proof.paste(b,(416,i*340))
        diff=ImageChops.difference(a,b)
        for name,x,y,w,h in s['boxes']+[['window',0,0,416,340]]:
            left,top,right,bottom=max(0,x),max(0,y),min(416,x+w),min(340,y+h)
            if s.get("panel") and (name=="fui-Option" or name.startswith(("fui-TagPickerOption","fui-Listbox"))):
                px,py,pw,ph=s["panel"][:4]
                left,top,right,bottom=max(left,px),max(top,py),min(right,px+pw),min(bottom,py+ph)
            if right<=left or bottom<=top: continue
            err=sum(ImageStat.Stat(diff.crop(tuple(map(round,[left,top,right,bottom])))).mean)/3
            scores.append([i,j,name,round(err,4)])
proof.save(d/'proof.png')
with (d/'scores.csv').open('w',newline='',encoding="utf-8") as f:
    w=csv.writer(f);w.writerow(['case','step','slot','mae']);w.writerows(scores)
print(len(scores),sum(s[-1]>=10 for s in scores),sorted(scores,key=lambda s:-s[-1])[:4])
assert max(s[-1] for s in scores)<10
