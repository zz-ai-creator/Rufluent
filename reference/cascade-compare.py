from pathlib import Path
from PIL import Image,ImageChops,ImageStat
import os
percent=int(os.getenv("CASCADE_SCALE","100"))
scale=percent/100
width,height=round(640*scale),round(320*scale)
folder=Path(__file__).resolve().parents[1]/'.local/menu'/str(percent)
proof=Image.new('RGB',(width*2,height*8))
profile="fractional" if os.getenv("CASCADE_FRACTIONAL")=="1" else "native"
errors=[]
for mode in range(8):
    rtl,edge,dark=bool(mode&4),bool(mode&2),bool(mode&1)
    pair=[]
    for pos,source in enumerate(['react',profile]):
        im=Image.open(folder/f'cascade-{source}-{mode}.png').convert('RGB')
        assert im.size==(width,height)
        assert im.getpixel((5,5))==((41,41,41) if dark else (255,255,255))
        proof.paste(im,(width*pos,height*mode))
        pair.append(im)
    delta=ImageChops.difference(*pair)
    x=428 if rtl!=edge else 32
    child=253 if x==428 else 207
    leaf=x if edge else 78 if rtl else 382
    def arrow(left,top):
        start=left+(11 if rtl else 149)
        return start,top,start+20,top+20
    def text(left,top):
        start=left+(111 if rtl else 13)
        return start,top,start+56,top+20
    button=512 if rtl!=edge else 32
    for label,rect in [('trigger',(button,32,button+96,64)),
                       ('Export text',text(x,109)),('Video text',text(child,148)),
                       ('WebM text',text(leaf,187)),('file',(x,64,x+180,174)),('export',(child,103,child+180,213)),
                       ('video',(leaf,142,leaf+180,218)),('first arrow',arrow(x,109)),
                       ('second arrow',arrow(child,148))]:
        mae=sum(ImageStat.Stat(delta.crop(tuple(round(v*scale) for v in rect))).mean)/3
        print(mode,label,round(mae,3))
        limit=18 if 'arrow' in label else 10 if 'text' in label else 3
        if mae>=limit: errors.append((mode,label,round(mae,3)))
proof.save(folder/f'cascade-{profile}.png')
assert not errors,errors
