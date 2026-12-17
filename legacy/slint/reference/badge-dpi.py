from pathlib import Path
import csv,json,sys,math
from PIL import Image,ImageChops,ImageStat
root=Path(__file__).resolve().parents[1]/'.local/badge-dpi'
scales=list(map(int,sys.argv[1:])) or [125,150,175,200]
scores=[]
def extent(image,box):
    crop=image.crop(box)
    bg=Image.new('RGB',crop.size,image.getpixel((0,0)))
    return ImageChops.difference(crop,bg).point(lambda c:255 if c>2 else 0).getbbox()
for percent in scales:
    d=root/str(percent)
    scale=percent/100
    def px(v):return math.floor(v*scale+0.5)
    start=len(scores)
    for dark in (0,1):
        for shape in ['circular','rounded','square']:
            for away in (0,1):
                name=f'{dark}-{shape}-{away}'
                a,b=[Image.open(d/f'{prefix}{name}.png').convert('RGB') for prefix in ('','native-')]
                assert a.size==b.size==(px(896),px(752)),(percent,name,a.size,b.size)
                assert a.getpixel((0,0))==b.getpixel((0,0)),(percent,name)
                diff=ImageChops.difference(a,b)
                cells=json.loads((d/f'{name}.json').read_text(encoding="utf-8"))
                assert len(cells)==128
                for i,(x,y,w,h,text,*_) in enumerate(cells):
                    left=12+110*(i%8);top=9+44*(i//8)
                    box=tuple(map(px,(left,top,left+98,top+42)))
                    aa,bb=extent(a,box),extent(b,box)
                    if not w:
                        assert i>=80 and i%8==5 and not aa and not bb,(name,i,aa,bb)
                        continue
                    assert bool(aa)==bool(bb),(percent,name,i,aa,bb)
                    drift=max(abs(v-u) for v,u in zip(aa,bb)) if aa else 0
                    region=tuple(map(px,(x,y,x+w,y+h)))
                    err=sum(ImageStat.Stat(diff.crop(region)).mean)/3
                    kind='presence' if 32<=i<80 else 'counter' if i>=80 and i%8>=3 else 'badge'
                    scores.append([percent,name,i,kind,text,drift,err])
    group=scores[start:]
    assert len(group)==1464
    print(percent,'MAE >= 10',sum(r[-1]>=10 for r in group),'edge > 1px',sum(r[-2]>1 for r in group),'worst',max(group,key=lambda r:r[-1]))
with (root/'scores.csv').open('w',newline='',encoding="utf-8") as f:
    w=csv.writer(f);w.writerow(['dpi','case','index','kind','text','drift','mae']);w.writerows(scores)
# Keep native physical pixels in the proof, including half-pixel origins.
from PIL import ImageDraw
proof=Image.new('RGB',(1010,240*len(scales)),'#eeeeee')
draw=ImageDraw.Draw(proof)
for step,percent in enumerate(scales):
    d=root/str(percent)
    top=step*240
    for side,prefix in enumerate(['','native-']):
        x=side*504+6
        draw.text((x,top+2),f"{percent}%   "+('React v9' if not prefix else 'Slint 1.19.1'),fill='#151515')
        y=top+20
        for dark,row,cols,h in [(0,0,[0,1,2,6],28),(0,4,[0,3,4,5],20),(1,10,[3,4,6,7],20),(0,11,[3,4,6,7],24)]:
            with Image.open(d/f'{prefix}{dark}-circular-0.png') as im:
                cursor=x
                for col in cols:
                    left=8+110*col
                    y0=8+44*row
                    rect=(left,y0,left+60,y0+h)
                    part=im.crop(tuple(round(v*percent/100) for v in rect))
                    proof.paste(part,(cursor,y))
                    cursor+=part.width
                y+=part.height
proof.save(root/'proof.png')
assert all(r[-1]<10 and r[-2]<=1 for r in scores)
