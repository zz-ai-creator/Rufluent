from pathlib import Path
import csv,json
from PIL import Image,ImageChops,ImageStat
folder=Path(__file__).resolve().parents[1]/'.local/buttons'
rows=[]
for scheme in (0,1):
 for style in ['secondary','outline','primary','subtle','transparent']:
  for disabled in ('0','1','0-circular','0-square'):
   name=f'{scheme}-{style}-{disabled}'
   with Image.open(folder/f'{name}.png') as react,Image.open(folder/f'native-{name}.png') as native:
    assert react.size==native.size==(900,340)
    delta=ImageChops.difference(react.convert('RGB'),native.convert('RGB'))
    for i,item in enumerate(json.loads((folder/f'{name}.json').read_text(encoding="utf-8"))):
     x,y,w,h=map(round,item[:4])
     tile=delta.crop((x,y,x+w,y+h))
     mae=sum(ImageStat.Stat(tile).mean)/3
     rows.append([name,['small','medium','large'][i//6],['Button','ToggleButton','CompoundButton','MenuButton','SplitPrimary','SplitMenu'][i%6],round(mae,3)])
with (folder/'scores.csv').open('w',newline='',encoding="utf-8") as f:
 writer=csv.writer(f)
 writer.writerow(['case','size','target','mae'])
 writer.writerows(rows)
print(len(rows),sum(r[-1] for r in rows)/len(rows),sorted(rows,key=lambda r:-r[-1])[:5])

from base64 import b64encode
from collections import defaultdict
by_case=defaultdict(list)
for name,size,target,score in rows:
 by_case[name].append((size,target,score))
def data(name):
 return 'data:image/png;base64,'+b64encode((folder/(name+'.png')).read_bytes()).decode()
html="""<!doctype html><html lang="en"><meta charset="utf-8"><title>Rufluent · Buttons</title>
<style>body{font:14px 'Segoe UI',sans-serif;background:#f5f5f5;color:#242424;margin:24px auto;max-width:920px}select{padding:7px;border:1px solid #999;border-radius:4px}img{width:100%;display:block}p{line-height:1.6}figure{margin:12px 0}figcaption{font-weight:600;padding:6px 0}table{width:100%;text-align:left}td{background:white;padding:6px}</style>
<h1>Buttons</h1><p>Left to right, Button, ToggleButton, CompoundButton, MenuButton and SplitButton. Each column goes from small to large. Select a sample to compare both screenshots and each region’s RGB mean absolute error.</p>
<select onchange="document.querySelectorAll('section').forEach((e,i)=>e.hidden=i!==this.selectedIndex)">"""
for name in by_case:
 parts=name.split('-')
 label=('Dark' if parts[0]=='1' else 'Light')+' · '+parts[1]+' · '+('Disabled' if parts[2]=='1' else 'Default' if len(parts)==3 else parts[3]+' · Toggle Selected')
 html+=f'<option>{label}</option>'
html+='</select>'
for i,(name,scores) in enumerate(by_case.items()):
 html+='<section'+(' hidden' if i else '')+'>'
 for prefix,label in [('','Fluent UI React v9 · Chrome'),('native-','Rufluent · Slint')]:
  html+=f'<figure><figcaption>{label}</figcaption><img src="{data(prefix+name)}"></figure>'
 html+='<table><tr><th>Size</th>'+''.join(f'<th>{r[1]}</th>' for r in scores[:6])+'</tr>'
 for n in range(0,18,6):
  html+='<tr><td>'+scores[n][0]+'</td>'+''.join(f'<td>{r[2]}</td>' for r in scores[n:n+6])+'</tr>'
 html+='</table></section>'
(folder/'compare.html').write_text(html+'</html>',encoding='utf8')
if len(rows)!=720 or any(r[-1]>10 for r in rows):
 raise SystemExit('Button sample count or per-region regression limit exceeded')
