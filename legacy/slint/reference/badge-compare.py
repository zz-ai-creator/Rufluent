from pathlib import Path
from PIL import Image,ImageChops,ImageStat
import csv,json
folder=Path(__file__).resolve().parents[1]/'.local/badges'
proof=Image.new('RGB',(1792,1504))
rows=[]
exceptions=[]
for mode in (0,1):
 for shape in ['circular','rounded','square']:
  for away in (0,1):
    name=f'{mode}-{shape}-{away}'
    ref,actual=[Image.open(folder/(prefix+name+'.png')).convert('RGB') for prefix in ['','native-']]
    assert ref.size==actual.size==(896,752)
    if name in ('0-circular-0','1-rounded-1'):
        proof.paste(ref,(0,mode*752))
        proof.paste(actual,(896,mode*752))
    delta=ImageChops.difference(ref,actual)
    for i,cell in enumerate(json.loads((folder/(name+'.json')).read_text(encoding="utf-8"))):
        x,y,w,h=map(round,cell[:4])
        left=12+110*(i%8);top=9+44*(i//8)
        # Ignore <=2/255 surface compositing noise only when bounding painted pixels.
        def extent(im):
            tile=im.crop((left,top,left+98,top+42))
            return ImageChops.difference(tile,Image.new('RGB',tile.size,im.getpixel((0,0)))).point(lambda channel: 255 if channel>2 else 0).getbbox()
        a,b=extent(ref),extent(actual)
        assert bool(a)==bool(b) and (not a or max(abs(v-z) for v,z in zip(a,b))<=1),(name,i,a,b)
        if not w:
            assert i>=80 and i%8==5
            x=16+(i%8)*110;y=12+(i//8)*44
            assert not delta.crop((x,y,x+100,y+40)).getbbox()
            continue
        label='presence' if 32<=i<80 else 'counter' if i>=80 and i%8>=3 else 'badge'
        err=sum(ImageStat.Stat(delta.crop((x,y,x+w,y+h))).mean)/3
        rows.append([name,i,label,round(err,3)])
        if err>=10:
            exceptions.append((name,i,label,err,[im.crop((x-3,y-2,x+w+3,y+h+2)) for im in (ref,actual)]))
proof.save(folder/'comparison.png')
with (folder/'scores.csv').open('w',newline='',encoding="utf-8") as f:
 w=csv.writer(f);w.writerow(['case','index','type','mae']);w.writerows(rows)
for label in ['badge','presence','counter']:
 data=[r for r in rows if r[2]==label]
 print(label,len(data),round(sum(r[-1] for r in data)/len(data),3),sorted(data,key=lambda r:-r[-1])[:3])
assert len(rows)==1464
print('Regions at or above 10 MAE:',sum(r[-1]>=10 for r in rows))
from PIL import ImageDraw
review=Image.new('RGB',(900,120*max(1,len(exceptions))),'white')
draw=ImageDraw.Draw(review)
for n,(name,i,label,err,images) in enumerate(exceptions):
    top=120*n
    draw.text((8,top+4),f'{name}  {label} #{i}  MAE {err:.3f}    React (left) / Slint (right)',fill='black')
    for j,tile in enumerate(images):
        review.paste(tile.resize((tile.width*4,tile.height*4),Image.Resampling.NEAREST),(8+j*450,top+20))
review.save(folder/'review.png')

assert not exceptions, f"{len(exceptions)} regions at or above 10 MAE. See review.png"
