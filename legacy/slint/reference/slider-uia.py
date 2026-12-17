from pathlib import Path
import sys,time,json,ctypes,os
d=Path(__file__).resolve().parents[1]/'.local/slider-uia'
sys.path.insert(0,str(d.parent/'announce/python'))
import comtypes.client as client
from comtypes import COMError
uia=client.GetModule('UIAutomationCore.dll')
api=client.CreateObject(uia.CUIAutomation,interface=uia.IUIAutomation)
assert os.environ['RUFLUENT_BACKGROUND_TEST']=='1'
h=ctypes.c_void_p(int(sys.argv[1]))
user32=ctypes.WinDLL("user32")
user32.GetForegroundWindow.restype=ctypes.c_void_p
window=api.ElementFromHandle(h.value)
assert window.CurrentProcessId==int(sys.argv[2])
d.mkdir(exist_ok=True)
condition=api.CreatePropertyCondition(uia.UIA_ControlTypePropertyId,uia.UIA_SliderControlTypeId)
def read():
    assert user32.GetWindowLongW(h,-20)&0x08000008==0x08000000
    assert user32.GetForegroundWindow()!=h.value
    result=window.FindAll(uia.TreeScope_Descendants,condition)
    nodes={}
    for i in range(result.Length):
        el=result.GetElement(i)
        raw=el.GetCurrentPattern(uia.UIA_RangeValuePatternId)
        if not raw: continue
        pattern=raw.QueryInterface(uia.IUIAutomationRangeValuePattern)
        assert el.CurrentName not in nodes
        nodes[el.CurrentName]=(pattern,dict(orientation=el.CurrentOrientation,enabled=bool(el.CurrentIsEnabled),value=pattern.CurrentValue,
            minimum=pattern.CurrentMinimum,maximum=pattern.CurrentMaximum,step=pattern.CurrentSmallChange))
    return nodes
def wait_for(test):
    start=time.monotonic()
    while True:
        items=read()
        if test(items):return items
        if time.monotonic()-start>4:raise AssertionError({k:r for k,(_,r) in items.items()})
        time.sleep(.06)
page,direction=sys.argv[3:5]
spec=json.loads((d/f"{page}-{direction}-react.json").read_text(encoding="utf8"))
if page=="slider":
    edits=[("Level "+str(n),v) for n,v in [(0,73),(2,70),(5,-.625),(8,41),(11,30),(13,.875)]]
elif page=="channels":
    edits=[("hue",120),("saturation",20),("value",70),("alpha",30),("transparency",85)]
else:
    assert page=="color-area"
    edits=[("Alpha",90),("Hue",45),("Saturation",19),("Value",12)]
def matches(nodes):
    return set(spec)==set(nodes) and all(
        abs(nodes[name][1][key]-v)<.0001 for name,row in spec.items() for key,v in row.items())
def check(stage):
    nodes=wait_for(matches)
    report={name:row for name,(_,row) in nodes.items()}
    (d/f"{page}-{direction}-{stage}.json").write_text(json.dumps(report,indent=2),encoding="utf8")
    return nodes
nodes=check("initial")
for i,(name,val) in enumerate(edits):
    nodes[name][0].SetValue(val)
    spec[name]["value"]=val
    if page=="channels" and name in ("alpha","transparency"):
        spec["alpha" if name=="transparency" else "transparency"]["value"]=100-val
    nodes=check(i)
for name,row in spec.items():
    if not row['enabled']:
        try:nodes[name][0].SetValue(10)
        except COMError:pass
        time.sleep(.1)
        assert matches(read())
print(page,direction,len(spec),"UIA ranges,",len(edits),"independent SetValue actions passed")
