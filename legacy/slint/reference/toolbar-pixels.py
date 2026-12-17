from pathlib import Path
from PIL import Image, ImageChops, ImageStat
import csv,json,sys
dpi=int(sys.argv[1]) if len(sys.argv)>1 else 100
assert dpi in (100,125,150,200)
wpx,hpx=680*dpi//100,228*dpi//100
d=Path(__file__).resolve().parents[1]/('.local/toolbar-pixels'+(f'-{dpi}' if dpi!=100 else ''))
boxes=json.loads((d/'boxes.json').read_text(encoding='utf8'))
assert len(boxes)==9
rows=[]
profiles=[]
for scheme,regions in enumerate(boxes):
    assert len(regions)==18
    for frame in range(25):
        stem=f'{scheme}-{frame}'
        react=Image.open(d/f'{stem}.png').convert('RGB')
        native=Image.frombytes('RGBA',(wpx,hpx),(d/f'{stem}.rgba').read_bytes()).convert('RGB')
        assert react.size==native.size
        diff=ImageChops.difference(react,native)
        if frame==0:
            proof=Image.new('RGB',(wpx,3*hpx))
            for i,im in enumerate([react,native,diff]):proof.paste(im,(0,i*hpx))
            proof.save(d/f'proof-{scheme}.png')
        for i,(name,x,y,w,h) in enumerate(regions):
            target=(frame-1)//2
            if frame and i!=6*(target//4)+(0,1,3,4)[target%4]:continue
            crop=diff.crop(tuple(round(v*dpi/100) for v in (x,y,x+w,y+h)))
            if name=='divider':
                cx,cy=crop.width//2,crop.height//2
                profile=crop.crop((cx-5,cy,cx+5,cy+1))
                profiles.append(max(high for low,high in profile.getextrema()))
            rows.append([scheme,frame,i//6,name,round(sum(ImageStat.Stat(crop).mean)/3,3)])
with (d/'scores.csv').open('w',encoding='utf8',newline='') as f:
    csv.writer(f).writerows([['theme','frame','appearance','control','mae'],*rows])
bad=[r for r in rows if r[-1]>=10]
print(len(rows),'regions',len(bad),'over limit',sorted(rows,key=lambda r:-r[-1])[:5])
print(dpi,'DPI percent, peak divider channel difference',max(profiles))
assert len(rows)==378 and not bad
assert len(profiles)==27 and max(profiles)<=1,profiles
