from pathlib import Path
from PIL import Image,ImageStat,ImageChops
import json,csv
d=Path(__file__).resolve().parents[1]/'.local/avatar'
proof=Image.new('RGB',(2240,1660))
rows=[]
for dark in (0,1):
 for shape in ['circular','square']:
  for active in ['unset','active','inactive']:
    name=f'{dark}-{shape}-{active}'
    pair=[Image.open(d/(prefix+name+'.png')).convert('RGB') for prefix in ['','native-']]
    assert all(im.size==(1120,830) for im in pair)
    if name in ['0-circular-active','1-square-unset']:
        for i,im in enumerate(pair):proof.paste(im,(1120*i,830*dark))
    delta=ImageChops.difference(*pair)
    for i,box in enumerate(json.loads((d/(name+'.json')).read_text(encoding="utf-8"))):
        x,y,w,h=map(round,box[:4])
        pad=(4 if w<=48 else 6 if w<=64 else 8) if active=='active' and i<56 else 0
        x1,y1,x2,y2=x-pad,y-pad,x+w+pad,y+h+pad
        region=['initials','presence','fallback','colorful'][i//14] if i<56 else 'stack' if i<76 else 'spread'
        err=sum(ImageStat.Stat(delta.crop((x1,y1,x2,y2))).mean)/3
        rows.append([name,i,region,round(err,3)])
overflow=Image.new('RGB',(600,196))
pair=[Image.open(d/(prefix+'more.png')).convert('RGB') for prefix in ['','native-']]
for i,im in enumerate(pair):overflow.paste(im.crop((212,538,512,734)),(i*300,0))
rows.append(['overflow',0,'popup',round(sum(ImageStat.Stat(ImageChops.difference(*pair).crop((243,584,481,682))).mean)/3,3)])
rtl=Image.new("RGB",(1120,1280))
for dark in range(2):
 for extra in range(2):
    name=f"rtl-{dark}-{extra}"
    pair=[Image.open(d/(prefix+name+".png")).convert("RGB") for prefix in ["","native-"]]
    delta=ImageChops.difference(*pair)
    for k,im in enumerate(pair):
        rtl.paste(im.crop((0,670,1120,830)),(0,(4*dark+2*extra+k)*160))
    for j,y in enumerate([682,756]):
        for i,(x,size) in enumerate(zip([20,132,290,482,750],[16,24,32,48,64])):
            step=size+([8,10,16,16,20] if j else [-2,-4,-4,-8,-8])[i]
            for slot in range(4-extra):
                left=x+slot*step
                err=sum(ImageStat.Stat(delta.crop((left,y,left+size,y+size))).mean)/3
                rows.append([name,20*j+4*i+slot,'rtl-spread' if j else 'rtl-stack',round(err,3)])
rtl.save(d/'rtl.png')
proof.save(d/'comparison.png')
overflow.save(d/'overflow.png')
with (d/'scores.csv').open('w',newline='',encoding="utf-8") as f:
 w=csv.writer(f);w.writerow(['case','index','region','mae']);w.writerows(rows)
for name in ['initials','presence','fallback','colorful','stack','spread','popup','rtl-stack','rtl-spread']:
 group=[r for r in rows if r[2]==name]
 print(name,round(sum(r[-1] for r in group)/len(group),3),max(group,key=lambda r:r[-1]),sum(r[-1]>=10 for r in group))
assert len(rows)==1293

assert all(row[-1]<10 for row in rows),max(rows,key=lambda row:row[-1])
