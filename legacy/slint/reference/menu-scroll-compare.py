from pathlib import Path
from PIL import Image,ImageChops,ImageStat
folder=Path(__file__).resolve().parents[1]/'.local/menu'
proof=Image.new('RGB',(1280,1280))
for mode in (0,1):
 def load(name):
    img=Image.open(folder/f'{name}-{mode}.png').convert('RGB')
    assert img.size==(640,320)
    assert img.getpixel((1,1))==((41,41,41) if mode else (255,255,255))
    return img
 for i,(label,name) in enumerate([('Grid','home'),('Console','branch'),('More','bottom')]):
    ref=load('scroll-'+label)
    actual=load(name)
    if i<2:
        proof.paste(ref,(0,640*mode+320*i))
        proof.paste(actual,(640,640*mode+320*i))
    diff=ImageChops.difference(ref,actual)
    for region in [(207,69,387,259),[(209,103,385,141),(384,225,561,261),(209,219,385,257)][i]]:
        mae=sum(ImageStat.Stat(diff.crop(region)).mean)/3
        print(mode,label,region,round(mae,3))
        assert mae<10,(label,region,mae)
 # Wheel must move from Grid to the same bottom content as End, ignoring focus and scroll thumb.
 area=(216,85,364,212)
 error=ImageChops.difference(load('bottom').crop(area),load('wheel').crop(area))
 assert sum(ImageStat.Stat(error).mean)/3<2
 assert sum(ImageStat.Stat(ImageChops.difference(load('home').crop(area),load('wheel').crop(area))).mean)/3>5
proof.save(folder/'scroll-comparison.png')
