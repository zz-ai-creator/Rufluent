from pathlib import Path
import csv,json,argparse
from PIL import Image,ImageChops,ImageStat
parser=argparse.ArgumentParser()
parser.add_argument('--profile',choices=['text','text-lcd','text-control'],default='text')
d=Path(__file__).resolve().parents[1]/'.local'/parser.parse_args().profile
cases=json.loads((d/'tests.json').read_text(encoding="utf-8"))
scores=[]
proof=Image.new('RGB',(944,462*3))
for c in cases:
    a,b,g=[Image.open(d/(prefix+str(c['id'])+'.png')).convert('RGB') for prefix in ('','native-','gray-')]
    assert a.size==b.size==(960,520)
    if c['id'] in (0,4,2):
        for col,img in enumerate([a,b]):
            proof.paste(img.crop((0,10,472,472)),(col*472,c['family']*462))
    for i,box in enumerate(c['boxes']):
        x,y,w,h=[round(box[k]) for k in ['x','y','width','height']]
        rect=(x,y,x+w,y+h)
        r,n=[im.crop(rect) for im in [a,b]]
        def ink(im):
            bg=Image.new('RGB',im.size,a.getpixel((0,0)))
            return ImageChops.difference(im,bg).convert('L').point(lambda v:255 if v>24 else 0).getbbox()
        u,v=ink(r),ink(n)
        assert u and v,(c['id'],i)
        roi=(min(u[0],v[0]),0,max(u[2],v[2]),h)
        mae=sum(ImageStat.Stat(ImageChops.difference(r,n).crop(roi)).mean)/3
        gray=g.crop(rect)
        control=sum(ImageStat.Stat(ImageChops.difference(r,gray).crop(roi)).mean)/3
        vs_gray=sum(ImageStat.Stat(ImageChops.difference(n,gray).crop(roi)).mean)/3
        scores.append([c['id'],i,box['font'],'+'.join(box['faces']),box['size'],box['weight'],h,v[0]-u[0],v[1]-u[1],v[2]-u[2],v[3]-u[3],round(control,3),round(vs_gray,3),round(mae,3)])
proof.save(d/'proof.png')
with (d/'scores.csv').open('w',newline='',encoding="utf-8") as f:
    writer=csv.writer(f)
    writer.writerow(['case','row','font','react_face','size','weight','height','left','top','right','bottom','react_lcd_vs_gray','slint_vs_gray','ink_mae'])
    writer.writerows(scores)
print(len(scores),'regions',sum(s[-1]>=10 for s in scores),'MAE >= 10',max(s[-1] for s in scores))
print('Native vs grayscale >=10',sum(s[-2]>=10 for s in scores),'React LCD vs grayscale >=10',sum(s[-3]>=10 for s in scores))
assert len(scores)==288
assert max(abs(x) for s in scores for x in s[7:11])<=1, 'Text bounds drift'
assert max(s[-1] for s in scores)<10, 'Text pixel comparison failed'
