import json
from pathlib import Path
from PIL import Image

root = Path(__file__).resolve().parents[1] / '.local/select-group'
proof = Image.new('RGB', (4*296, 740))
cases=json.loads((root/'tests.json').read_text(encoding="utf-8"))
assert [(c['dark'],c['rtl']) for c in cases]==[(d,r) for d in (False,True) for r in (False,True)]
for case in cases:
    i = case['id']
    fitted = Image.open(root/f'fit-{i}.png').convert('RGB')
    # Five options and either one actual heading or three separate runs of one group.
    rows = 8 if case['rtl'] else 6
    border = fitted.getpixel((296, 56))
    bottom = max(y for y in range(56, 370) if fitted.getpixel((296, y)) == border)
    assert bottom == 57 + 28 * rows, (i, bottom, rows)
    for row, name in enumerate(['open', 'end']):
        im = Image.open(root/f'{name}-{i}.png').convert('RGB')
        assert im.size==(568,370),im.size
        proof.paste(im.crop((0,0,296,370)), (296*i,370*row))
        blues = [y for y in range(57,337) if im.getpixel((148,y))[2]-im.getpixel((148,y))[0]>60]
        start = 309 if row else 197
        assert blues == list(range(start,start+28)), (i,name,blues)
        def ink(y):
            bg = im.getpixel((148,y))[0]
            return [(x,abs(im.getpixel((271-x if case['rtl'] else 24+x,y2))[0]-bg))
                    for x in range(8,125) for y2 in range(y-10,y+10)]
        header, active, disabled = [ink(y-56*row) for y in (127,155,183)]
        edge = lambda line: min(x for x,d in line if d>24)
        assert 13 <= edge(active)-edge(header) <= 19
        assert 24 < max(d for x,d in disabled) < max(d for x,d in active)*0.6
proof.save(root/'proof.png')
print("Grouped Select passed in four theme and direction combinations, twelve popup frames")
