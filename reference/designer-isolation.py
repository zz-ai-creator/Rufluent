from pathlib import Path
from PIL import Image, ImageChops
import json

root = Path(__file__).resolve().parents[1]
themes = json.loads((root/'catalog/themes.json').read_text(encoding="utf-8"))['themes']
def rgb(token):
    return tuple(bytes.fromhex(themes['webLightTheme'][token][1:]))

for step in (0,813,928):
    a,b = [Image.open(root/f'.local/designer-{mode}-{step}.png').convert('RGB')
           for mode in ('default','custom-dark')]
    for frame in (a,b):
        assert frame.getpixel((720,640)) == rgb('colorBrandBackground')
        assert frame.getpixel((700,310)) == rgb('colorNeutralBackground1')
        assert frame.getpixel((step or 740,182)) == rgb('colorCompoundBrandStroke')
    assert a.getpixel((300,40)) != b.getpixel((300,40))
    assert a.getpixel((320,420)) != b.getpixel((320,420))
    # The serialized palette text varies. The chrome must remain identical.
    for box in [(700,6,1088,184),(700,565,1088,678)]:
        diff = ImageChops.difference(a.crop(box), b.crop(box))
        assert not diff.getbbox(), (step,box,diff.getbbox())
print('Three export tabs isolated from the designer theme')
