from pathlib import Path
import sys,time,json
d=Path(__file__).resolve().parents[1]/'.local/announce'
sys.path.insert(0,str(d/'python'))
import comtypes.client as client
uia=client.GetModule('UIAutomationCore.dll')
api=client.CreateObject(uia.CUIAutomation,interface=uia.IUIAutomation)
window=api.ElementFromHandle(int(sys.argv[1]))
assert window.CurrentProcessId==int(sys.argv[2])
def nodes():
    result=window.FindAll(uia.TreeScope_Descendants,api.CreateTrueCondition())
    return [result.GetElement(i) for i in range(result.Length)]
def until(f):
    start=time.monotonic()
    while time.monotonic()-start<3:
        row=f()
        if row:return row
        time.sleep(.04)
    raise AssertionError('UIA timeout for '+name)
report=[]
for name,text,priority in [('Save','Changes saved',1),('Save','Changes saved',1),('Connection','Connection lost',2),('Upload','Upload complete',1)]:
    button=until(lambda:next((x for x in nodes() if x.CurrentControlType==uia.UIA_ButtonControlTypeId and x.CurrentName==name),None))
    button.GetCurrentPattern(uia.UIA_InvokePatternId).QueryInterface(uia.IUIAutomationInvokePattern).Invoke()
    prev=report[-1]['node'] if report and report[-1]['text']==text else None
    def matching():
        for x in nodes():
            if x.CurrentName==text and x.GetCurrentPropertyValue(uia.UIA_LiveSettingPropertyId)==priority:
                key=list(x.GetRuntimeId())
                if key!=prev:return dict(text=text,node=key,priority=priority)
    report.append(until(matching))
print(report)
(d/'windows.json').write_text(json.dumps(report,indent=2),encoding="utf-8")
