from pathlib import Path
from PIL import Image,ImageChops,ImageStat
folder=Path(__file__).resolve().parents[1]/'.local/menu'
proof=Image.new('RGB',(600,520))
for mode in (0,1):
    pair=[]
    for pos,source in enumerate(['react','native']):
        im=Image.open(folder/f'{source}-{mode}.png').convert('RGB')
        assert im.size==(300,260)
        assert im.getpixel((5,5))==((41,41,41) if mode else (255,255,255))
        proof.paste(im,(300*pos,260*mode))
        pair.append(im)
    diff=ImageChops.difference(*pair)
    for label,rect in [('trigger',(32,32,128,64)),('popup',(32,64,228,208)),('shadow',(24,208,236,226))]+[(i,(44,69+i*34,96,101+i*34)) for i in range(4)]:
        mae=sum(ImageStat.Stat(diff.crop(rect)).mean)/3
        print(mode,label,round(mae,3))
        assert mae<10,(mode,label,mae)
    for p in [(40,40),(40,78)]:
        assert pair[0].getpixel(p)==pair[1].getpixel(p),(p,[im.getpixel(p) for im in pair])
proof.save(folder/'comparison.png')
