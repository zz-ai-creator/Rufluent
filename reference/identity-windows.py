from pathlib import Path
import sys,time,json
d=Path(__file__).resolve().parents[1]/'.local/rendering'
sys.path.insert(0,str(d.parent/'announce/python'))
import comtypes.client as client
uia=client.GetModule('UIAutomationCore.dll')
api=client.CreateObject(uia.CUIAutomation,interface=uia.IUIAutomation)
window=api.ElementFromHandle(int(sys.argv[1]))
assert window.CurrentProcessId==int(sys.argv[2])
def buttons():
    result=window.FindAll(uia.TreeScope_Descendants,api.CreatePropertyCondition(uia.UIA_ControlTypePropertyId,uia.UIA_ButtonControlTypeId))
    return {x.CurrentName:x for x in (result.GetElement(i) for i in range(result.Length))}
names=['Workspace','Panel','Explicit','Custom']
report=[]
for row in json.loads((d/'ids.json').read_text(encoding="utf-8"))[:2]:
    start=time.monotonic()
    while True:
        nodes=buttons()
        ids=[nodes[n].CurrentAutomationId if n in nodes else None for n in names]
        if ids==row['expected']:break
        if time.monotonic()-start>3:raise AssertionError(ids)
        time.sleep(.05)
    report.append(ids)
    nodes['Workspace'].GetCurrentPattern(uia.UIA_InvokePatternId).QueryInterface(uia.IUIAutomationInvokePattern).Invoke()
print(report)
(d/'windows.json').write_text(json.dumps(report,indent=2),encoding="utf-8")
