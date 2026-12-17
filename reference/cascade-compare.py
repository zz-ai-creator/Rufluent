from pathlib import Path
from PIL import Image,ImageChops,ImageStat
folder=Path(__file__).resolve().parents[1]/'.local/menu'
proof=Image.new('RGB',(1280,640))
for mode in (0,1):
    pair=[]
    for pos,source in enumerate(['react','native']):
        im=Image.open(folder/f'cascade-{source}-{mode}.png').convert('RGB')
        assert im.size==(640,320)
        assert im.getpixel((5,5))==((41,41,41) if mode else (255,255,255))
        proof.paste(im,(640*pos,320*mode))
        pair.append(im)
    delta=ImageChops.difference(*pair)
    for label,rect in [('file',(32,64,212,174)),('export',(207,103,387,213)),('video',(382,142,562,218)),('first arrow',(181,109,201,129)),('second arrow',(356,148,376,168))]:
        mae=sum(ImageStat.Stat(delta.crop(rect)).mean)/3
        print(mode,label,round(mae,3))
        assert mae<(18 if 'arrow' in label else 3)
proof.save(folder/'cascade.png')
