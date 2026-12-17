from pathlib import Path
from PIL import Image
import json
from itertools import groupby
root=Path(__file__).resolve().parents[1]
themes=json.loads((root/'catalog/themes.json').read_text(encoding="utf-8"))['themes']
for i,(name,tokens) in enumerate(themes.items()):
    frames=set()
    for p in range(9):
        with Image.open(root/f'.local/theme-check/{p}-{i}.png') as img:
            assert img.size==(1060,744)
            rgb=img.convert('RGB')
            def color(x,y):return '#%02x%02x%02x'%rgb.getpixel((x,y))
            assert color(248,12)==tokens['colorNeutralBackground2'],(i,p,color(248,12))
            assert color(16,56+32*p)=='#0078d4',(i,p,color(16,56+32*p))
            area=rgb.crop((250,92,1004,710))
            assert len(area.getcolors(100000))>5,(name,p)
            if p==6:
                # Fixed 1060x744 viewport, Default Values column, before scrolling.
                column=rgb.crop((560,95,724,701)).convert('L')
                bg=column.getpixel((0,0))
                ink=(any(abs(column.getpixel((x,y))-bg)>45 for x in range(column.width)) for y in range(column.height))
                runs=[(k,len(list(g))) for k,g in groupby(ink)]
                # At least a header and two complete groups, with no merged text lines.
                assert sum(not k and n>=20 for k,n in runs)>=3,(name,runs)
                assert max(n for k,n in runs if k)<=20,(name,runs)
            frames.add(hash(area.tobytes()))
    assert len(frames)==9,name
print('63 native theme frames checked for size, surface, navigation, and distinct content')
