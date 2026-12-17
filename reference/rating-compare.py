from pathlib import Path
from PIL import Image,ImageChops,ImageStat
import csv
folder=Path(__file__).resolve().parents[1]/'.local/rating'
proof=Image.new('RGB',(1552,1536))
rows=[]
for dark in (0,1):
 for c,color in enumerate(['neutral','brand','marigold']):
  def load(prefix):
    return Image.open(folder/f'{prefix}{dark}-{color}.png').convert('RGB')
  pair=[load(''),load('native-')]
  for j,im in enumerate(pair):
    assert im.size==(776,256)
    proof.paste(im,(776*j,256*(dark*3+c)))
  delta=ImageChops.difference(*pair)
  def score(name,x,y,w,h):
    error=sum(ImageStat.Stat(delta.crop((x,y,x+w,y+h))).mean)/3
    rows.append([dark,color,size,name,round(error,3)])
  for i,size in enumerate([12,16,20,28]):
    y=16+i*60
    for x,n,label in [(16,5,'score'),(190,5,'display'),(460,1,'compact'),(620,4,'empty')]:
        top=y+(2 if size==12 and x in [190,460] else 0)
        score(label,x,top,n*size,size)
        if n==5:
            score(label+'-left',x+3*size,top,size//2,size)
            score(label+'-right',x+3*size+size//2,top,size//2,size)
        if x in [190,460]:score(label+'-label',x+n*size,y,90,max(16,size))
  hover=[load('hover-'),load('hover-native-')]
  for i,im in enumerate(hover):
    assert ImageChops.difference(im,pair[i]).crop((72,196,128,224)).getbbox()
  delta=ImageChops.difference(*hover)
  score('hover',16,196,140,28)
a,b=[Image.open(folder/name).convert('RGB') for name in ('keyboard.png','keyboard-native.png')]
delta=ImageChops.difference(a,b)
size=12
score('keyboard',62,14,16,16)
for im in (a,b):assert im.getpixel((68,14))!=im.getpixel((68,12))
proof.save(folder/'comparison.png')
with (folder/'scores.csv').open('w',newline='',encoding="utf-8") as f:
 w=csv.writer(f);w.writerow(['dark','color','size','region','mae']);w.writerows(rows)
print(len(rows),sum(r[-1] for r in rows)/len(rows),sorted(rows,key=lambda r:-r[-1])[:6])

assert len(rows)==247 and all(r[-1]<10 for r in rows)
