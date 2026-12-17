from pathlib import Path
from PIL import Image,ImageChops,ImageStat,ImageDraw
import csv
d=Path(__file__).resolve().parents[1]/".local/avatar-pie"
out=Image.new("RGB",(1280,1920),"white")
panels=Image.new("RGB",(496,680),"white")
errors=[]
with (d/"regions.csv").open("w",newline="",encoding="utf-8") as f:
    writer=csv.writer(f)
    writer.writerow(["theme","direction","px","case","mae"])
    for row,(dark,rtl) in enumerate([(0,0),(0,1),(1,0),(1,1)]):
        mode=["Light","Dark"][dark]
        direction=["LTR","RTL"][rtl]
        a,b=[Image.open(d/f"{n}-{dark}-{rtl}.png").convert("RGB") for n in ("react","native")]
        for i,im in enumerate((a,b)):
            out.paste(im.crop((0,0,640,450)),(640*i,24+row*480))
            ImageDraw.Draw(out).text((640*i+12,6+row*480),["React v9","Slint"][i]+" / "+mode+" / "+direction,fill="black")
        for size,y in zip([24,32,48,56,72,96],[12,56,108,176,252,344]):
            for i in range(6):
                x=12+i*104
                box=(x,y,x+size,y+size)
                err=sum(ImageStat.Stat(ImageChops.difference(a.crop(box),b.crop(box))).mean)/3
                writer.writerow([mode,direction,size,["one","two","three","four","wide+tall","wide+tall+wide"][i],err])
                errors.append(err)
            for x in range(116+size//2-3,116+size//2+3):
                pt=(x,y+size//4)
                assert max(abs(u-v) for u,v in zip(a.getpixel(pt),b.getpixel(pt)))<=2,pt
        for col,n in enumerate(["popup","native-more"]):
            panel=Image.open(d/f"{n}-{dark}-{rtl}.png").convert("RGB").crop((217,36,455,182))
            if not col:
                popup=panel
            else:
                diff=ImageChops.difference(popup,panel)
                for i in range(4):
                    err=sum(ImageStat.Stat(diff.crop((9,9+32*i,229,41+32*i))).mean)/3
                    writer.writerow([mode,direction,24,f"popup-{i}",err])
                    errors.append(err)
            panels.paste(panel,(col*248,row*170+20))
            ImageDraw.Draw(panels).text((col*248,2+row*170),["React v9","Slint"][col]+" / "+mode+" / "+direction,fill="black")
panels.save(d/"panels.png")
out.save(d/"comparison.png")
print(len(errors),sum(errors)/len(errors),max(errors))
assert max(errors)<10
