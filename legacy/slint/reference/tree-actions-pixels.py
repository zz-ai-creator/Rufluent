"""Compare real Gallery keyboard focus states against React."""
import csv
import json
import os
import sys
from pathlib import Path
from PIL import Image, ImageChops, ImageStat, ImageDraw
from hidden_viewer import run_hidden

root = Path(__file__).resolve().parents[1]
dpi = int(sys.argv[1]) if len(sys.argv)>1 else 100
assert dpi in (100,125,150)
scale = dpi/100
def px(v):
    return round(v*scale)
def rect(coords):
    return tuple(map(px,coords))
controlled = '--controlled' in sys.argv
out = root / '.local/tree-actions' / (('controlled-' if controlled else '')+str(dpi))
if controlled:
    os.environ['RUFLUENT_TREE_CONTROLLED']='1'
else:
    os.environ.pop('RUFLUENT_TREE_CONTROLLED',None)
cases = json.loads((out/'cases.json').read_text('utf8'))
assert len(cases) == (32 if controlled else 144)
os.environ['SLINT_SCALE_FACTOR'] = str(scale)
os.environ['SLINT_BACKEND'] = 'winit-skia-software'
os.environ['RUFLUENT_BACKGROUND_TEST'] = '1'
if '--rescore' not in sys.argv:
    run_hidden(root/'.local/text-cargo/debug/tree-actions-pixels.exe', out)
scores = []
stride=80 if controlled else 44
proof = Image.new('RGB', (px(760), px(stride)*len(cases)))

def mae(diff, mask=None):
    return sum(ImageStat.Stat(diff, mask).mean)/3

for case in cases:
    i, state = case['id'], case['state']
    rtl, small, dark = case['rtl'], case['small'], case['dark']
    h = 24 if small else 32
    a = Image.open(out/f'{i}.png').convert('RGB')
    raw = (out/f'{i}.rgba').read_bytes()
    assert len(raw)==px(380)*px(180)*4
    b = Image.frombytes('RGBA',(px(380),px(180)),raw).convert('RGB')
    b.save(out/f'native-{i}.png')
    assert a.size == b.size == (px(380),px(180)), (a.size,b.size)
    box=(16,16,364,20+h+2)
    strip=(20 if rtl else 296,20,84 if rtl else 360,20+h)
    diff=ImageChops.difference(a,b)
    # Score only the outer three logical pixels, including the rounded corners.
    mask = Image.new('L', a.size)
    draw = ImageDraw.Draw(mask)
    for pad, fill in [(3,255),(0,0)]:
        draw.rectangle((px(20-pad),px(20-pad),px(360+pad)-1,px(20+h+pad)-1),fill=fill)
    scores.append([i,state,rtl,small,dark,'focus-frame',mae(diff,mask)])
    regions = {'row':box, 'strip':strip}
    if controlled:
        regions['other-strip']=(strip[0],22+h,strip[2],22+2*h)
    for j,(x,y,w,height) in enumerate(case['buttons']):
        regions[f'button-{j}']=(x,y,x+w,y+height)
    for name,region in regions.items():
        scores.append([i,state,rtl,small,dark,name,mae(diff.crop(rect(region)))])
    for j,img in enumerate((a,b)):
        proof.paste(img.crop(rect((0,16,380,24+2*h if controlled else 20+h+2))),(j*px(380),px(stride)*i))
proof.save(out/'proof.png')
with (out/'scores.csv').open('w',encoding='utf8',newline='') as f:
    writer=csv.writer(f)
    writer.writerow(['id','state','rtl','small','dark','region','mae'])
    writer.writerows(scores)
failed=[r for r in scores if r[-1]>=10]
print(dpi,'worst frame',round(max(r[-1] for r in scores if r[-2]=='focus-frame'),4),len(scores),'regions',len(failed),'failed',sorted(scores,key=lambda s:-s[-1])[:3])
assert len(scores)==(144 if controlled else 704) and not failed
