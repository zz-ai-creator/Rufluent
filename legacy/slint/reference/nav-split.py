import csv,json,sys
dynamic="--dynamic" in sys.argv
states="--states" in sys.argv
nested="--nested" in sys.argv
from pathlib import Path
from PIL import Image,ImageChops,ImageStat
d=Path(__file__).resolve().parents[1]/('.local/nav-split-dynamic' if dynamic else '.local/nav-split-states' if states else '.local/nav-nested' if nested else '.local/nav-split')
out=next((d.parent/p/d.name for p in ('text-lcd','text-control') if '--'+p in sys.argv),d)
cases=json.loads((d/'tests.json').read_text(encoding="utf-8"))
assert [len(c['steps']) for c in cases]==([13,13,15,15,17,17,12,12] if dynamic else [15]*6+[17]*6+[11]*2 if states else [17]*4 if nested else [15]*4+[9]*4)
samples=[(0,3),(0,4),(0,7),(0,10),(1,8),(1,12),(2,6),(2,14),(3,9),(3,15)] if nested else [(0,0),(0,1),(0,8),(1,10),(2,3),(3,11),(4,6),(5,3),(6,4),(7,5)]
if dynamic:
    samples=[]
    for i,c in enumerate(cases):
        steps=c['steps']
        slot=c['mode']-7
        if slot==4:
            assert [s['checked'] for s in steps]==[False]*6+[True,True,False,False,True,True]
            assert steps[-1]['events']=='pin-pin-pin'
            assert all(s['focus']==3 for s in steps[4:])
            samples.extend((i,j) for j in (5,6,8))
        else:
            command=['save','more','pin'][slot-1]
            assert steps[-1]['events']==f'{command}-Home-{command}'
            assert [s['focus'] for s in steps[slot+3:slot+5]]==[-1,-1]
            assert steps[-1]['focus']==slot
            assert all(s['checked']==(slot==3 and 5<=j<15) for j,s in enumerate(steps))
            samples.extend([(i,slot+3),(i,len(steps)-1)])
if states:
    samples=[(i,j) for i in range(6) for j in (7,12)]
    samples.extend((c["id"],len(c["steps"])-5+min(2,c["mode"]-4)) for c in cases[6:])
    for c in cases:
        if c['mode']>=4:
            enabled=[i for i in range(1,4) if c['mode'] not in (7,i+3)]
            order=[-1,0,0]+[i for i in enabled for _ in range(2)]+[-1]+enabled[::-1]+[0]
            assert [s['focus'] for s in c['steps'][:-6]]==order
            clicks=[i if i in enabled else -1 for i in range(1,4)]
            assert [s['focus'] for s in c['steps'][-6:]]==[0]+clicks+[clicks[-1],0]
            commands=[['save','more','pin'][i-1] for i in enabled]
            assert c['steps'][-1]['events'].split('-')==['Home']+commands*2+['Home']
            continue
        assert all(s['checked']==(c['mode']==2) for s in c['steps'])
        if c['mode']==3:assert c['steps'][-1]['events']=='Home-Home'
proof=Image.new('RGB',(680,130*len(samples)))
scores=[]
for case in cases:
    i=case['id']
    for j,s in enumerate(case['steps']):
        a,b=[Image.open((out if p else d)/f'{p}{i}-{j}.png').convert('RGB') for p in ('','native-')]
        assert a.size==b.size==(340,130)
        if (i,j) in samples:
            y=samples.index((i,j))*130
            proof.paste(a,(0,y));proof.paste(b,(340,y))
        diff=ImageChops.difference(a,b)
        boxes=s['boxes']+[[0,0,340,130]]
        if nested:
            assert bool(s['tip'])==(j in (4,5,6,7,8,9,12,13,14))
            boxes.append([20,28,300,28 if case['small'] else 40])
            if s['tip']: boxes.append(s['tip'])
            elif j in (10,15): boxes.append(case['steps'][8]['tip'])
        for k,(x,y,w,h) in enumerate(boxes):
            mae=sum(ImageStat.Stat(diff.crop((x,y,x+w,y+h))).mean)/3
            scores.append([i,j,s['key'],k,round(mae,4)])
proof.save(out/'proof.png')
with (out/'scores.csv').open('w',newline='',encoding="utf-8") as f:
    w=csv.writer(f);w.writerow(['case','step','key','region','mae']);w.writerows(scores)
print(len(scores),sum(r[-1]>=10 for r in scores),sorted(scores,key=lambda r:-r[-1])[:8])
assert len(scores)==(684 if dynamic else 1284 if states else 520 if nested else 504) and max(r[-1] for r in scores)<10
