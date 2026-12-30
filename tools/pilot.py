from pathlib import Path
import json,sys,subprocess,tempfile,hashlib
from PIL import Image,ImageChops
cli,ruvis,ref=sys.argv[1:]
ref=Path(ref)
root=Path(tempfile.mkdtemp(dir='target/rust',prefix='pilot-')).resolve()
print(root,flush=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
report={'cli':sha(Path(cli)), 'cases':{}, 'issues':[]}
if not __debug__:
 raise RuntimeError('Run without -O to enable assertions')
for key in ['light-1','light-2','dark-1','dark-2']:
 theme,ratio=key.split('-')
 scale=int(ratio)
 web=json.loads((ref/f'{key}.json').read_bytes())['states']
 steps=json.loads(Path('examples/pilot/test.json').read_bytes())
 checks=[{'inspect':label} for label in ('Account','Save','Name')]
 def shot(name):return {'screenshot':(root/f'{key}-{name}.png').as_posix()}
 steps=steps[:1]+checks+[shot('rest')]+steps[1:3]+[shot('focus')]+steps[3:9]+[shot('edit')]+steps[9:]
 scenario=root/f'{key}.json'
 scenario.write_text(json.dumps(steps))
 p=subprocess.run([cli,'test','-p','rufluent-pilot','--engine','native','--ruvis-path',ruvis,'--scenario',str(scenario),'--theme',theme,'--scale',ratio,'--json'],capture_output=True)
 (root/f'{key}.trace.json').write_bytes(p.stdout)
 d=json.loads(p.stdout)
 assert d['ok'],str(d['diagnostics'])[:500]
 assert set(web)=={'rest','focus','edit'}
 assert web['edit']['events']==['Save','A','AB']
 assert [web[s]['focus'] for s in ['rest','focus','edit']]==['BODY','BUTTON','INPUT']
 assert d['behavior']=='rust' and not d['requiresVm']
 assert len(d['steps'])==len(steps) and all(x['ok'] for x in d['steps'])
 case=report['cases'][key]={'steps':len(steps),'edges':{},'frames':{}}
 for row,part in zip(d['steps'][1:4],('text','button','input'),strict=True):
  native=row['layoutBounds']
  base=web['rest']['boxes'][part]
  def edges(box):
   return [box['x'],box['y'],box['x']+box['width'],box['y']+box['height']]
  delta=max(abs(x-y) for x,y in zip(edges(native),edges(base)))
  case['edges'][part]=delta
  if delta>1: report['issues'].append([key,part,'layout'])
  if part!='text':
   sem=row['semantics']
   assert (sem['role'],sem['name'])=={'button':('Button','Save'),'input':('TextInput','Name')}[part]
 for name,state in web.items():
  path=ref/f'{key}-{name}.png'
  assert state['frames']==[sha(path)]*5
  a,b=[Image.open(x).convert('RGB') for x in [path,root/path.name]]
  assert a.size==b.size
  diff=ImageChops.difference(a,b)
  diff.save(root/f'{key}-{name}-diff.png')
  frame=case['frames'][name]={'sha256':sha(root/path.name),'reference':sha(path),'exactDifferences':sum(bool(max(rgb)) for rgb in diff.get_flattened_data())}
  for part in ['text','button','field']:
   box=state['boxes'][part]
   x,y,right,bottom=edges(box)
   region=diff.crop(tuple(round(v*scale) for v in (x-4,y-4,right+4,bottom+4)))
   count=sum(max(rgb)>8 for rgb in region.get_flattened_data())
   area=region.width*region.height
   frame[part]=dict(over8=count,area=area,peak=max(c[1] for c in region.getextrema()))
   if count*100>area:report['issues'].append([key,name,part,'pixels'])
   if part=='text':continue
   # Sample flat fill and all four stroke midpoints away from glyphs.
   l,t,r,bm=[round(v*scale) for v in (x,y,right,bottom)]
   points=[(l,(t+bm)//2),(r-1,(t+bm)//2),((l+r)//2,t),((l+r)//2,bm-1),(r-10*scale,(t+bm)//2)]
   frame[part]['flatPeak']=max(max(diff.getpixel(pt)) for pt in points)
   if frame[part]['flatPeak']>1:report['issues'].append([key,name,part,'flat'])
  print(key,name,frame['exactDifferences'])
 (root/'report.json').write_text(json.dumps(report,indent=2))
if report['issues']:raise SystemExit(report['issues'])
