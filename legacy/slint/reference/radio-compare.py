from pathlib import Path
from PIL import Image,ImageChops,ImageStat
import csv,json
folder=Path(__file__).resolve().parents[1]/'.local/radio'
proof=Image.new('RGB',(1992,960))
rows=[]
for mode in (0,1):
 boxes=json.loads((folder/f'{mode}.json').read_text(encoding="utf-8"))
 assert len(boxes)==36
 for state in ['','focus-']:
    pair=[]
    for pos,prefix in enumerate(['','native-']):
        im=Image.open(folder/f'{state}{prefix}{mode}.png').convert('RGB')
        assert im.size==(996,480)
        if state:proof.paste(im,(996*pos,480*mode))
        pair.append(im)
    delta=ImageChops.difference(*pair)
    for i,(root,dot,label) in enumerate(boxes):
        for name,(x,y,w,h) in [('option',root),('dot',dot),('label',label)]:
            x,y,w,h=map(round,(x,y,w,h))
            if name=='label' and i<24:y+=2;h-=4
            area=(x,y,x+w,y+h)
            err=sum(ImageStat.Stat(delta.crop(area)).mean)/3
            rows.append([mode,state or 'rest',i,name,round(err,3)])
        if i==8 and state:
            area=(670,14,742,50)
            rows.append([mode,state,i,'focus',round(sum(ImageStat.Stat(delta.crop(area)).mean)/3,3)])
            for im in pair:assert im.getpixel((680,14))!=im.getpixel((680,12))
 for kind in ['unchecked','checked']:
    for action in ['hover','pressed']:
        state=kind+'-'+action+'-'
        pair=[Image.open(folder/f'{state}{prefix}{mode}.png').convert('RGB') for prefix in ['','native-']]
        assert pair[0].getpixel((32,32))==pair[1].getpixel((32,32)),(state,mode)
        foreground=[im.crop((52,22,78,42)).convert('L').getextrema()[mode] for im in pair]
        assert foreground[0]==foreground[1],(state,mode,foreground)
        delta=ImageChops.difference(*pair)
        for tag,area in [('dot',(24,24,40,40)),('label',(52,22,78,42))]:
            err=sum(ImageStat.Stat(delta.crop(area)).mean)/3
            rows.append([mode,state,0,tag,round(err,3)])
        print(mode,state,rows[-2][-1],rows[-1][-1])
proof.save(folder/'comparison.png')
with (folder/'scores.csv').open('w',newline='',encoding="utf-8") as f:
 w=csv.writer(f);w.writerow(['dark','state','index','region','mae']);w.writerows(rows)
for name in ['option','dot','label','focus']:
 group=[r for r in rows if r[-2]==name]
 print(name,len(group),round(sum(r[-1] for r in group)/len(group),3),max(group,key=lambda r:r[-1]))

assert len(rows)==450 and all(r[-1]<10 for r in rows)
