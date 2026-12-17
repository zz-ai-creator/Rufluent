from pathlib import Path
import csv,json
import numpy as np
from PIL import Image
import sys
root=Path(__file__).resolve().parents[1]/('.local/message-provider' if '--provider' in sys.argv else '.local/message-bar')
profile=sys.argv[sys.argv.index('--profile')+1] if '--profile' in sys.argv else None
assert profile in (None,'text-lcd','text-control')
out=root.parent/profile/root.name if profile else root
proof=Image.new('RGB',(1120,1088))
scores=[]
diagnostics=[]
cases=json.loads((root/'tests.json').read_text(encoding="utf-8"))
themes=9 if '--provider' in sys.argv else 2
assert [(c['id'],c['scheme'],c['rtl']) for c in cases]==[(i,i//2,bool(i%2)) for i in range(themes*2)]
for case in cases:
    if profile:
        assert len(case['replay'])==23 and len(case['steps'])==10
        assert [s['events'] for s in case['replay'][2:21:2]]==case['steps']
        assert case['replay'][-1]['events']==case['last']
    i=case['id']
    for frame in ('base','focus'):
        if not profile and i>=4 and frame!='base':continue
        images=[Image.open((out if engine=="native" else root)/f'{engine}-{i}-{frame}.png').convert('RGB') for engine in ('react','native')]
        assert all(im.size==(560,544) for im in images)
        if frame=='focus' and i in [0,3]:
            for k,image in enumerate(images):
                proof.paste(image,(560*k,544*(i//3)))
        react,native=[np.asarray(image,dtype=float) for image in images]
        diff=np.abs(react-native)
        for row,boxes in enumerate(case['boxes']):
            for name,x,y,w,h,alt in boxes:
                if name=='fui-MessageBarBody':
                    title=next(b for b in boxes if b[0]=='fui-MessageBarTitle')
                    x=title[1]+title[3]
                    w=96
                region=diff[round(y):round(y+h),round(x):round(x+w)]
                assert region.size and np.isfinite(region.mean())
                if region.mean()>=10:
                    r,n=[a[round(y):round(y+h),round(x):round(x+w)] for a in (react,native)]
                    ideal=np.abs(r-np.median(r,axis=2,keepdims=True)).mean()
                    gray=np.abs((r-n)@np.array([.2126,.7152,.0722])).mean()
                    # Per pixel minimum over all scalar coverages of the same two RGB inks.
                    colors,counts=np.unique(n.reshape(-1,3),axis=0,return_counts=True)
                    bg=colors[counts.argmax()]
                    fg=colors[np.argmax(np.linalg.norm(colors-bg,axis=1))]
                    ratios=np.divide(r-bg,fg-bg,out=np.zeros_like(r),where=fg!=bg)
                    candidates=np.clip(ratios,0,1)[...,None]*(fg-bg)+bg
                    floor=np.abs(r[...,None,:]-candidates).mean(axis=3).min(axis=2).mean()
                    residual=np.abs(np.cross(n-bg,fg-bg)).max()/max(1,np.linalg.norm(fg-bg))
                    diagnostics.append([i,frame,row,alt or name,region.mean(),ideal,gray,floor,residual])
                scores.append([i,frame,row,alt or name,round(float(region.mean()),3)])
with (out/'diagnostics.csv').open('w',newline='',encoding="utf-8") as f:
    w=csv.writer(f)
    w.writerow(['case','frame','row','element','mae','best_gray_mae','luma_mae','best_two_ink_mae','max_off_axis'])
    w.writerows(diagnostics)
proof.save(out/'proof.png')
with (out/'scores.csv').open('w',newline='',encoding="utf-8") as f:
    w=csv.writer(f)
    w.writerow(['case','frame','row','element','mae'])
    w.writerows(scores)
for name in sorted(set(s[3] for s in scores)):
    group=[s for s in scores if s[3]==name]
    print(len(group),max(group,key=lambda s:s[-1]),sum(s[-1]>=10 for s in group))
if profile:
    assert len(scores)==(1476 if '--provider' in sys.argv else 328)
    print(len(scores),'regions,',sum(s[-1]>=10 for s in scores),'over threshold')
assert max(s[-1] for s in scores)<10
