from pathlib import Path
from PIL import Image, ImageChops, ImageStat
import json
import sys
search='--search' in sys.argv
single=search or '--single' in sys.argv
suite='search-dpi' if search else 'input-dpi' if single else 'textarea-dpi'
count=36 if single else 30
items=[0,1,2,3,5,7,25,31] if search else [1,5,7,25,31] if single else [1,5,7,25]
for dpi in [100,125,150,175,200]:
 scores=[]
 edges=[]
 for case in range(18):
  scheme=case//2
  d=Path(__file__).resolve().parents[1]/'.local'/suite/str(dpi)
  a=Image.open(d/f'{case}.png').convert('RGB')
  b=Image.frombytes('RGBA',a.size,(d/f'{case}.rgba').read_bytes()).convert('RGB')
  boxes=json.loads((d/f'{case}.json').read_text())
  assert len(boxes)==count and a.size==((1152 if single else 960)*dpi//100,600*dpi//100)
  delta=ImageChops.difference(a,b)
  radius=round((10 if scheme>=7 else 5)*dpi/100)
  for x,y,r,z in boxes:
   for left in [x,r-radius]:
    scores.append(sum(ImageStat.Stat(delta.crop((left,z-radius,left+radius,z))).mean)/3)
  for x,y,r,z in boxes:
   cx,cy=(x+r)//2,(y+z)//2
   for strip in [(cx-5,y-1,cx+5,y+5),(cx-5,z-5,cx+5,z+1),
                 (x-1,cy-5,x+5,cy+5),(r-5,cy-5,r+1,cy+5)]:
    edges.append(sum(ImageStat.Stat(delta.crop(strip)).mean)/3)
 assert len(scores)==36*count and len(edges)==72*count
 for case in range(18):
  outline=scores[case*count*2:case*count*2+8]
  assert sum(outline)/8<10,(dpi,case,outline)
 assert max(scores)<13,(dpi,max(scores))
 assert sum(edges)/len(edges)<1 and max(edges)<5,(dpi,max(edges))
 print(dpi,len(edges),'edge MAE',round(sum(edges)/len(edges),3),'max',round(max(edges),3),'case/item',divmod(edges.index(max(edges))//4,count))
 print(dpi,len(scores),'corner MAE',round(sum(scores)/len(scores),2),'max',round(max(scores),2))
 stats={}
 icons=[]
 for case in [0,3,12,15]:
  boxes=json.loads((d/f'{case}.json').read_text())
  for item in items:
   x,y,r,z=boxes[item]
   z-=item%6*dpi
   x-=item//6*192*dpi//100
   r=x+176*dpi//100
   y=8*dpi//100
   cx=(x+r)//2
   for state in ['hover','press','focus','outside']:
    stem=d/f'{case}-{item}-{state}'
    a=Image.open(stem.with_suffix('.png')).convert('RGB')
    b=Image.frombytes('RGBA',a.size,stem.with_suffix('.rgba').read_bytes()).convert('RGB')
    diff=ImageChops.difference(a,b)
    mae=lambda box:round(sum(ImageStat.Stat(diff.crop(box)).mean)/3,2)
    regions=[mae((cx-9,z-6,cx+9,z+1)),mae((cx-9,y-1,cx+9,y+5)),
             mae((x,z-12,x+12,z)),mae((r-12,z-12,r,z))]
    assert a.size==(192*dpi//100,dpi)
    assert regions[0]<10 and max(regions[1:])<5,(dpi,case,item,state,regions)
    stats.setdefault(state,[]).extend(regions)
    if search:
     size=item%3
     pad=6+2*size+int(item<30)
     glyph=16+4*size
     top=8+(24+8*size-glyph)/2
     for slot in ['search','dismiss']:
      left=8+pad if (slot=='search') != bool(case%2) else 184-pad-glyph
      box=tuple(round(v*dpi/100) for v in (left,top,left+glyph,top+glyph))
      error=mae(box)
      assert error<10,(dpi,case,item,state,slot,error)
      if slot=='search' or state!='hover':
       for image in (a,b):
        assert len(image.crop(box).getcolors(10000))>1,(dpi,case,item,state,slot)
      icons.append(error)
 if search:
  assert len(icons)==256
  print(dpi,'search and dismiss slot maximum',max(icons))
 assert len(stats)==4 and all(len(values)==16*len(items) for values in stats.values())
 print(dpi,'interaction region maxima',{state:max(values) for state,values in stats.items()})
