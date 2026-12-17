from pathlib import Path
from PIL import Image, ImageChops
import json
root = Path(__file__).resolve().parents[1]
themes = json.loads((root/'catalog/themes.json').read_text(encoding="utf-8"))['themes']
assert len(themes) == 7
frames = [Image.open(root/f'.local/theme-grid/{i}.png').convert('RGB') for i in range(7)]
def panel(frame, i):
    x,y = (i%4)*240, (i//4)*240
    return frame.crop((x,y,x+240,y+240))
for i, (name, tokens) in enumerate(themes.items()):
    baseline = Image.open(root/f'.local/theme-grid/global-{i}.png').convert('RGB')
    assert not ImageChops.difference(panel(frames[i],0),panel(baseline,0)).getbbox()
    expected = panel(baseline,i+1)
    assert expected.getpixel((0,0)) == tuple(bytes.fromhex(tokens['colorNeutralBackground1'][1:]))
    for box in [(0,0,240,136),(0,136,240,195),(0,195,240,240)]:
        assert len(expected.crop(box).getcolors(65536)) > 12, (name,box)
    assert expected.getpixel((22,211)) == tuple(bytes.fromhex(tokens['colorBrandBackground'][1:])),name
    for outer, frame in enumerate(frames):
        diff = ImageChops.difference(expected,panel(frame,i+1))
        assert not diff.getbbox(),(outer,name,diff.getbbox())
print('49 scoped panels exactly match the corresponding global render')
