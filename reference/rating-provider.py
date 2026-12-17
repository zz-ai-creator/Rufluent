from PIL import Image,ImageChops
for i in range(8):
    img=Image.open(f'.local/rating-provider/{i}.png').convert('RGB')
    for n in range(9):
        left,right=[img.crop((x,n*40,x+180,n*40+40)) for x in (0,180)]
        assert len(left.getcolors(7200))>3,(i,n)
        assert not ImageChops.difference(left,right).getbbox(),(i,n)
        if i%2==0 and i<4:
            rtl=Image.open(f'.local/rating-provider/{i+1}.png').convert('RGB').crop((0,n*40,180,n*40+40))
            # The filled half must switch sides, even on the asymmetric star path.
            bg=left.getpixel((0,0))
            def mass(im,x):
                return sum(sum(abs(a-b) for a,b in zip(im.getpixel((u,v)),bg)) for u in range(x,x+14) for v in range(6,34))
            assert mass(left,104)>mass(left,118) and mass(rtl,62)>mass(rtl,48),(i,n)
print('72 exact pairs')
react=Image.open('.local/rating/rtl.png').convert('RGB').crop((16,196,156,224))
native=Image.open('.local/rating-provider/3.png').convert('RGB').crop((20,6,160,34))
from PIL import ImageStat
for i in range(5):
    delta=ImageChops.difference(react,native).crop((i*28,0,(i+1)*28,28))
    mae=sum(ImageStat.Stat(delta).mean)/3
    assert mae<10,(i,mae)
print('5 React RTL stars passed')
