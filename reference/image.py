from pathlib import Path
import csv
import json
import numpy as np
from PIL import Image, ImageChops

import sys
import os
scale = float(os.environ.get('SLINT_SCALE_FACTOR','1'))
w0,h0 = round(840*scale),round(708*scale)
m,n = round(4*scale),round(6*scale)
alpha = '--alpha' in sys.argv
root = Path(__file__).resolve().parents[1] / ('.local/image-alpha' if alpha else '.local/image')
if scale != 1:
    root = root.with_name(f'{root.name}-{round(scale*100)}')
count = 72 if alpha else 144
proof = Image.new('RGB', (2*w0,2*h0))
scores = []
if alpha:
    mask = np.asarray(Image.open(root/'landscape.png').convert('RGBA'))[:,:,3]
    assert mask.shape == (96,160)
    assert (mask[:32]==0).all() and np.all((mask[32:64]>=127)&(mask[32:64]<=128)) and (mask[64:]==255).all()
pairs = 0
cases = json.loads((root/'tests.json').read_text(encoding="utf-8"))
assert len(cases)==count
assert len({(c['bitmap'], c['rtl'], c['scheme'], c['bordered'], c['shadow']) for c in cases})==count
for expected,case in enumerate(cases):
    # Keep the Rust loop and the browser manifest in lockstep on replay.
    assert case['id']==expected
    assert (case['bitmap'],case['rtl'],case['scheme'],case['bordered'],case['shadow']) == (
        alpha or expected>=72, bool(expected//36%2), expected//4%9, bool(expected//2%2), bool(expected%2))
    assert len(case['boxes'])==25
    i = case['id']
    if scale!=1:
        raw = root/f'native-{i}.raw'
        data = raw.read_bytes()
        assert len(data)==w0*h0*4
        Image.frombytes('RGBA',(w0,h0),data).convert('RGB').save(root/f'native-{i}.png',compress_level=1)
        raw.unlink()
    frames = [Image.open(root/f'{engine}-{i}.png').convert('RGB') for engine in ('react','native')]
    assert all(im.size==(w0,h0) for im in frames)
    if alpha and not case['shadow']:
        unshadowed = frames
        previous = case
    if alpha and case['shadow']:
        assert not previous['shadow'] and all(previous[k]==case[k] for k in ('rtl','scheme','bordered','boxes'))
    if i in (3,7):
        for k,frame in enumerate(frames):
            proof.paste(frame,(w0*k,h0*case['scheme']))
    difference = np.asarray(ImageChops.difference(*frames))
    for index,b in enumerate(case['boxes']):
        x,y,r,t = [round(b[key]*scale) for key in ('left','top','right','bottom')]
        if alpha:
            # The source's top third and all letterbox padding are transparent.
            for sx in (x+(r-x)//3, x+2*(r-x)//3):
                if abs(sx-round(sx/(42*scale))*42*scale)<2: sx+=3
                sy = y+(t-y)//5
                stripe = (183,227,255) if (sx//(42*scale))%2==0 else (247,196,169)
                assert all(im.getpixel((sx,sy))==stripe for im in frames), (i,index,sx,sy)
            if case['shadow']:
                # Keep clear of antialiased corners. Shadow must not tint any
                # fully transparent, half-transparent or opaque interior sample.
                core = (x+(r-x)//3, y+round(5*scale), r-(r-x)//3, t-round(5*scale))
                for base,with_shadow in zip(unshadowed,frames):
                    assert base.crop(core).tobytes()==with_shadow.crop(core).tobytes(), (i,index)
                pairs += 1
        inside = difference[y:t,x:r]
        outside = difference[y-m:t+n,x-m:r+m]
        halo = (outside.sum()-inside.sum())/(outside.size-inside.size)
        scores.append([i,index//5,index%5,round(inside.mean(),3),round(halo,3)])
proof.save(root/'proof.png')
with (root/'scores.csv').open('w',newline='',encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(['case','column','row','image_mae','halo_mae'])
    w.writerows(scores)
for col in (3,4):
    print(len(scores),max(scores,key=lambda s:s[col]),sum(s[col] >= 6 for s in scores))
if alpha:
    assert pairs==900
    print('Transparent shadow toggles', pairs)
assert len(scores)==count*25
for start in range(0,count,36):
    rows=[s for s in scores if start<=s[0]<start+36]
    print(start,len(rows),max(r[3] for r in rows),max(r[4] for r in rows),sum(max(r[3:])>=6 for r in rows))
    assert len(rows)==900
assert all(max(s[3:]) < 6 for s in scores)
