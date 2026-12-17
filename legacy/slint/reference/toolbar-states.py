from pathlib import Path
from PIL import Image,ImageChops,ImageStat
import csv,json,sys
d=Path(__file__).resolve().parents[1]/'.local/toolbar-stack'
cases=json.loads((d/'states.json').read_text(encoding='utf8'))
assert len(cases)==72
rows=[]
for c in cases:
    n,f=c['id'],c['dpi']
    if len(sys.argv)>1 and str(n) not in sys.argv[1:]:continue
    assert len(c['states'])==7
    for state in c['states']:
        k,i=state['name'],state['index']
        assert state['focus']==(k in ('selected','focus','command','space','pressed')) and state['hover']==(k in ('hover','pressed','disabled')) and state['down']==(k in ('space','pressed')),(n,state)
        a,b=[Image.open(d/f'{prefix}{n}-{k}.png').convert('RGB') for prefix in ['', 'native-']]
        assert a.size==b.size==(480*f,240*f),(n,a.size,b.size)
        diff=ImageChops.difference(a,b)
        def score(slot,x,y,w,h):
            crop=diff.crop(tuple(round(v*f) for v in (x,y,x+w,y+h)))
            rows.append([n,f,c['scheme'],c['rtl'],k,slot,round(sum(ImageStat.Stat(crop).mean)/3,3)])
        _,x,y,w,h=c['boxes'][i]
        score('button',x-2,y-2,w+4,h+4)
        # A low regional average alone can miss a missing subtle hover fill.
        sample=(round((x+8)*f),round((y+9)*f))
        assert a.getpixel(sample)==b.getpixel(sample),(n,k,sample,a.getpixel(sample),b.getpixel(sample))
        if k in ('selected','focus','command','space'):
            col=round((x+w/2)*f)
            band=range(round((y-2)*f),round((y+4)*f))
            for im in (a,b):
                assert any(im.getpixel((col,j))!=im.getpixel((0,0)) for j in band),(n,k,'empty focus edge')
        if i>=3:
            m=c['metrics'][i-3]
            score('glyph',*m['icon'])
            score('caption',x,m['icon'][1]+m['icon'][3],w,float(m['line'][:-2]))
        if k=='hover':score('retained',c['boxes'][3][1]-2,y-2,w+4,h+4)
if len(sys.argv)==1:
    samples=[(0,'command'),(2,'space'),(30,'command'),(30,'space'),(32,'hover'),(48,'pressed'),(56,'disabled'),(68,'command')]
    proof=Image.new('RGB',(840,8+sum(round(72*cases[n]['dpi'])+8 for n,k in samples)),(207,207,207))
    top=8
    for n,k in samples:
        f=cases[n]['dpi']
        start={'disabled':204,'pressed':12,'hover':12}.get(k,12)
        box=tuple(round(v*f) for v in (start,88,start+208,160))
        for col,prefix in enumerate(['','native-']):
            tile=Image.open(d/f'{prefix}{n}-{k}.png').convert('RGB').crop(box)
            proof.paste(tile,(col*420+(420-tile.width)//2,top))
        top+=tile.height+8
    proof.save(d/'states-proof.png')
with (d/('state-scores.csv' if len(sys.argv)==1 else 'sample-scores.csv')).open('w',encoding='utf8',newline='') as out:
    writer=csv.writer(out)
    writer.writerow(['case','dpi','theme','rtl','state','region','mae'])
    writer.writerows(rows)
print(len(rows),sum(r[-1]>=10 for r in rows),sorted(rows,key=lambda r:-r[-1])[:8])
assert len(rows)==18*(len(sys.argv)-1 if len(sys.argv)>1 else 72) and all(r[-1]<10 for r in rows)
