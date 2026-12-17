from pathlib import Path
from PIL import Image,ImageChops,ImageStat
import csv
folder=Path(__file__).resolve().parents[1]/'.local/menu'
proof=Image.new('RGB',(1200,840))
rows=[]
for dark in (0,1):
 for idx,state in enumerate(['choice','changed']):
    pair=[]
    for pos,source in enumerate(['react','native']):
        im=Image.open(folder/f'{state}-{source}-{dark}.png').convert('RGB')
        assert im.size==(300,420)
        assert im.getpixel((5,5))==((41,41,41) if dark else (255,255,255))
        proof.paste(im,(600*idx+300*pos,420*dark))
        pair.append(im)
    diff=ImageChops.difference(*pair)
    rects={'popup':(32,64,228,356),'trigger':(32,32,128,64),'switch':(173,325,213,345),
           'header':(45,69,95,101),'header2':(45,210,125,242),'divider':(33,203,227,204),'divider2':(33,312,227,313)}
    for i,y in enumerate([101,133,165,242,274]):
        rects['check'+str(i)]=(43,y+8,59,y+24)
        rects['text'+str(i)]=(65,y,114,y+32)
        for im in pair:
            visible=len(im.crop(rects['check'+str(i)]).getcolors(1000))>1
            assert visible==(i in ([0,3] if idx==0 else [1,4])),(i,state,dark)
    for label,rect in rects.items():
        mae=sum(ImageStat.Stat(diff.crop(rect)).mean)/3
        rows.append([dark,state,label,round(mae,3)])
with (folder/'choice.csv').open('w',newline='',encoding="utf-8") as f:
    w=csv.writer(f)
    w.writerow(['dark','state','region','mae'])
    w.writerows(rows)
proof.save(folder/'choice.png')
print(len(rows),sorted(rows,key=lambda x:-x[-1])[:6])
print([r for r in rows if r[2]=='popup'])
assert all(row[-1]<10 for row in rows)
