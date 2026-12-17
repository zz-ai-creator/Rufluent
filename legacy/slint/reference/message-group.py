from pathlib import Path
import json
import numpy as np
from PIL import Image

root=Path(__file__).resolve().parents[1]/'.local/message-group'
proof=Image.new('RGB',(960,6*164))
results=[]
for case in json.loads((root/'tests.json').read_text(encoding="utf-8")):
    i=case['id']
    def frame(name,engine='native'):
        return np.array(Image.open(root/f'{engine}-{i}-{name}.png').convert('RGB'),float)
    base=frame('base')
    blank=frame('empty')
    assert np.ptp(blank[:160])==0
    assert np.array_equal(frame('last')[48:84],base[120:156])
    assert np.array_equal(frame('last')[84:156],blank[84:156])
    scores=[]
    for state in ('base','removed','restored'):
        for y in (48,84,120):
            scores.append(round(float(abs(frame(state)[y:y+36]-frame(state,'react')[y:y+36]).mean()),3))
    assert max(scores)<10, scores
    # Compare the status icon with its steady state to estimate opacity and displacement.
    def icon(image):
        pixels=np.abs(image[:84,34:52]-blank[:84,34:52]).sum(axis=(1,2))
        return pixels.sum(),np.average(np.arange(84),weights=pixels)
    mass,center=icon(base)
    exit_frame=frame('exit')
    enter_frame=frame('enter')
    fade,offset=icon(enter_frame)
    slide=center-offset
    if case['reduced']:
        assert np.array_equal(exit_frame,frame('removed'))
    else:
        assert case['exit'][0]['frames']==[{'opacity':'1'},{'opacity':'0'}]
        assert case['exit'][0]['duration']==250
        strength,y=icon(exit_frame)
        assert 0.03<strength/mass<0.97 and abs(y-center)<1
        assert np.array_equal(exit_frame[84:156],base[84:156])
    if case['both'] and not case['reduced']:
        assert case['enter'][1]['frames'][0]['translate']=='0px -100%'
        assert 1<slide<35 and abs(slide-36*(1-fade/mass))<2,(slide,fade/mass)
    else:
        assert np.array_equal(enter_frame,base)
    results.append(dict(case=i,mae=scores,enterOffset=round(float(slide),2),enterOpacity=round(float(fade/mass),3)))
    for col,img in enumerate((exit_frame,enter_frame)):
        proof.paste(Image.fromarray(img[:164].astype('uint8')),(480*col,164*i))
print(results)
proof.save(root/'proof.png')
(root/'results.json').write_text(json.dumps(results,indent=2),encoding="utf-8")
