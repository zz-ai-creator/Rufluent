from pathlib import Path
import csv,json,sys
from PIL import Image
import numpy as np

dpi=int(sys.argv[2]) if len(sys.argv)>2 else 100
suite=sys.argv[3] if len(sys.argv)>3 else 'dropdown-focus'
assert suite in ('dropdown-focus','combobox-focus')
editable=suite=='combobox-focus'
count=6 if editable else 12
scale=dpi/100
def px(x):return int(x*scale+.5001)
def rect(*args):return tuple(map(px,args))
root=Path(__file__).resolve().parents[1]/'.local'/(suite+(f'-{dpi}' if dpi!=100 else ''))
out=root.parent/sys.argv[1]/root.name
cases=json.loads((root/'tests.json').read_text(encoding='utf8'))
assert sorted(c['id'] for c in cases)==list(range(9))
rows=[]
bounds=[]
proof=Image.new('RGB',rect(560,576))
for c in cases:
    n=c['id']
    assert len(c['steps'])==count
    for i,s in enumerate(c['steps']):
        index=i*2 if editable else i
        assert s['index']==index
        a=Image.open(root/f'react-{n}-{i}.png').convert('RGB')
        b=Image.open(out/f'native-{n}-{i}.png').convert('RGB')
        assert a.size==b.size==rect(560,192)
        x,y,w,h=s['box']
        left=20+index//2%2*280
        center=index//4*64+32
        box=s['field']
        assert abs(box['x']-left)<.1 and abs(box['width']-250)<.1
        half=box['height']/2
        assert abs(box['y']-center+half)<.1
        assert abs(w-h)<.1 and abs(w-[16,20,24][index//4])<.1
        diff=np.abs(np.asarray(a,float)-np.asarray(b,float))
        for name,area in [('field',diff[px(center-half):px(center+half),px(left):px(left+250)]),
                          ('clear',diff[px(y-2):px(y+h+2),px(x-2):px(x+w+2)]),
                          ('bottom',diff[px(center+half)-int(2*scale):px(center+half),px(left):px(left+250)])]:
            rows.append([n,i,name,float(area.mean())])
        if editable:
            # Sample the dominant selection color independently of glyph antialiasing.
            def selection(im):
                x0=left+4 if (index//2)%2==0 else left+250-100
                crop=im.crop(rect(x0,center-8,x0+96,center+8))
                bg=im.getpixel((px(left+125),px(center)))
                colors=sorted(crop.getcolors(100000),reverse=True)
                pixels,color=next((num,rgb) for num,rgb in colors if rgb!=bg)
                assert pixels>100*scale*scale,(n,i,pixels)
                # Isolate the selected run from the frame and the clear icon.
                area=np.asarray(im.crop(rect(x0,center-half+3,x0+96,center+half-3)))
                yy,xx=np.where((area==color).all(axis=2))
                assert len(yy)>=pixels,(n,i,color)
                assert xx.min()>0 and xx.max()+1<area.shape[1],(n,i)
                edges=np.array([xx.min(),yy.min(),xx.max()+1,yy.max()+1])
                return np.asarray(color,float),edges
            ca,ea=selection(a)
            cb,eb=selection(b)
            bounds.append([n,i,*ea,*eb,int(np.abs(ea-eb).max())])
            rows.append([n,i,'selection-color',float(np.abs(ca-cb).mean())])
        if n in (0,1) and (editable or i%2):
            for j,img in enumerate((a,b)):
                proof.paste(img.crop(rect(left-10,center-24,left+260,center+24)),rect(n*280,96*(index//2)+48*j))
if editable:
    with (out/'selection-bounds.csv').open('w',newline='',encoding='utf8') as f:
        csv.writer(f).writerows(bounds)
    assert len(bounds)==54 and all(b[3]==b[7] and b[5]==b[9] and b[-1]<=1 for b in bounds),bounds
    print('selection edges:',len(bounds),'different:',sum(b[-1]>0 for b in bounds),'max error:',max(b[-1] for b in bounds))
proof.save(out/'proof.png')
with (out/'scores.csv').open('w',newline='',encoding='utf8') as f:
    csv.writer(f).writerows(rows)
print(len(rows),sum(r[-1]>=10 for r in rows),sorted(rows,key=lambda r:-r[-1])[:6])
assert len(rows)==count*(36 if editable else 27) and all(r[-1]<10 for r in rows)
