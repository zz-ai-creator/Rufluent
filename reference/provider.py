from pathlib import Path
import json
from PIL import Image,ImageChops
root=Path(__file__).resolve().parents[1]
themes=list(json.loads((root/'catalog/themes.json').read_text(encoding="utf-8"))['themes'].values())
def tile(i,r,x,y,prefix=""):
    with Image.open(root/f'.local/provider/{prefix}{i}-{r}.png') as image:
        return image.convert('RGB').crop((240*x,150*y,240*(x+1),150*(y+1)))
def equal(a,b):
    return ImageChops.difference(a,b).getbbox() is None
for i,t in enumerate(themes):
    for r in [0,1]:
        expected=tile(i,r,0,0)
        assert expected.getpixel((1,1))==tuple(bytes.fromhex(t['colorNeutralBackground1'][1:]))
        for y,h in [(12,20),(36,16)]:
            line=expected.crop((16,y,224,y+h))
            ink=ImageChops.difference(line, Image.new("RGB",line.size,expected.getpixel((1,1)))).getbbox()
            assert ink and ink[2]-ink[0]>80 and ink[3]-ink[1]>=9,(i,r,y,ink)
            assert (ink[2]>=206 if r else ink[0]<=2),(i,r,y,ink)
        assert not equal(expected,tile(i,1-r,0,0))
        for x,y,theme,direction in [(0,1,i,r),(2,0,i,r),(1,0,0,0),(1,1,6,0),(2,1,2,0)]:
            ref=tile(theme,direction,x,y,"base-")
            assert equal(tile(i,r,x,y),ref),(i,r,x,y)
            assert ref.getpixel((1,1))==tuple(bytes.fromhex(themes[theme]['colorNeutralBackground1'][1:]))
print('70 nested provider panel comparisons passed')

from PIL import ImageStat
import csv
d=root/'.local/provider'
scores=[]
proof=Image.new('RGB',(1440,600))
for i in range(7):
    for r in [0,1]:
        file=d/f'react-{i}-{r}'
        boxes=json.loads(file.with_suffix('.json').read_text(encoding="utf-8"))
        assert len(boxes)==30
        a=Image.open(file.with_suffix('.png')).convert('RGB')
        b=Image.open(d/f'{i}-{r}.png').convert('RGB')
        assert a.size==b.size==(720,300)
        if (i,r) in [(0,0),(1,1)]:
            proof.paste(a,(0,300*i));proof.paste(b,(720,300*i))
        diff=ImageChops.difference(a,b)
        for item in boxes:
            x,y,w,h=[item[k] for k in ('x','y','width','height')]
            assert w>0 and h>0
            assert item['dir']==('rtl' if r and (x<240 or (x>=480 and y<150)) else 'ltr')
            region=tuple(map(round,(x,y,x+w,y+h)))
            mae=sum(ImageStat.Stat(diff.crop(region)).mean)/3
            scores.append([i,r,item['text'],x,y,w,h,round(mae,4)])
        for x in range(0,720,240):
            for y in (0,150):
                assert a.getpixel((x,y))==b.getpixel((x,y))
proof.save(d/'proof.png')
with (d/'scores.csv').open('w',newline='',encoding="utf-8") as f:
    writer=csv.writer(f);writer.writerow(['scheme','rtl','label','x','y','width','height','mae']);writer.writerows(scores)
print(len(scores),'React regions,',sum(s[-1]>=10 for s in scores),'over threshold',sorted(scores,key=lambda s:-s[-1])[:3])
assert len(scores)==420 and max(s[-1] for s in scores)<10
