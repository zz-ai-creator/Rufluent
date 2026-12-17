from pathlib import Path
from PIL import Image,ImageChops,ImageStat
import csv,json
folder=Path(__file__).resolve().parents[1]/'.local/fields'
rows=[]
proof=Image.new('RGB',(1980,1200))
for mode in [0,1]:
 for appearance in ['outline','underline','filled-darker','filled-lighter','filled-darker-shadow','filled-lighter-shadow']:
  for orientation in ['vertical','horizontal']:
   name=f'{mode}-{appearance}-{orientation}'
   ref,actual=[Image.open(folder/(prefix+name+'.png')).convert('RGB') for prefix in ['','native-']]
   assert actual.size==ref.size==(990,600)
   if appearance=='outline' and orientation==('horizontal' if mode else 'vertical'):
    proof.paste(ref,(0,mode*600))
    proof.paste(actual,(990,mode*600))
   delta=ImageChops.difference(ref,actual)
   for i,boxes in enumerate(json.loads((folder/(name+'.json')).read_text(encoding="utf-8"))):
    for label,b in zip(['field','label','input','text']+(['validation'] if len(boxes)==6 else [])+['hint'],boxes):
     x,y,w,h=map(round,b)
     if h==0:continue
     if label=='text':
        x+=2;y+=2;h-=4;w=110
     if label in ['validation','hint']:w=120
     region=(x,y,x+w,y+h)
     error=sum(ImageStat.Stat(delta.crop(region)).mean)/3
     rows.append([name,['small','medium','large'][i//5],['placeholder','error','warning','success','disabled'][i%5],label,round(error,3)])
with (folder/'fields.csv').open('w',newline='',encoding="utf-8") as f:
 w=csv.writer(f);w.writerow(['case','size','state','region','mae']);w.writerows(rows)
proof.save(folder/'comparison.png')
for label in ['field','label','input','text','validation','hint']:
 data=[r for r in rows if r[3]==label]
 print(len(data),label,round(sum(r[-1] for r in data)/len(data),3),max(data,key=lambda r:r[-1]))

assert len(rows)==2016
assert all(r[-1]<10 for r in rows)

from base64 import b64encode
cases=list(dict.fromkeys(r[0] for r in rows))
html='''<!DOCTYPE html><html lang="en"><meta charset="utf-8"><title>Rufluent · Field</title>
<style>body{background:#f5f5f5;color:#242424;font:14px "Segoe UI",sans-serif;margin:24px auto;max-width:1000px}select,button{padding:7px 12px;margin:6px 6px 12px 0;border:1px solid #bbb;background:white;border-radius:4px}img{max-width:100%;display:block}h2{font-size:16px}header{position:sticky;top:0;background:#f5f5f5}body.flip .react,body.flip-alt .native{display:none}</style>
<header><h1>Field · Label · Input</h1>Each column shows small, medium, large. Rows show placeholder, error, warning, success, and disabled states.<br>
<select onchange="document.querySelectorAll('section').forEach((n,i)=>n.hidden=i!==this.selectedIndex)">'''
for case in cases:
 mode,rest=case.split('-',1)
 appearance,layout=rest.rsplit('-',1)
 html+='<option>'+('Dark' if mode=='1' else 'Light')+' · '+appearance+' · '+('Horizontal' if layout=='horizontal' else 'Vertical')+'</option>'
html+='''</select><button onclick="document.body.className=''">Stacked comparison</button><button onclick="document.body.className='flip-alt'">React</button><button onclick="document.body.className='flip'">Slint</button></header>'''
for i,case in enumerate(cases):
 html+='<section'+(' hidden' if i else '')+'>'
 for cls,prefix,title in [('react','','Fluent UI React 9.75.0'),('native','native-','Slint 1.19.1')]:
  data=b64encode((folder/(prefix+case+'.png')).read_bytes()).decode()
  html+=f'<div class="{cls}"><h2>{title}</h2><img src="data:image/png;base64,{data}"></div>'
 html+='</section>'
(folder/'compare.html').write_text(html+'</html>',encoding='utf8')
