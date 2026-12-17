from pathlib import Path
import sys,time,json
d=Path(__file__).resolve().parents[1]/'.local/nav-uia'
sys.path.insert(0,str(d.parent/'announce/python'))
from comtypes import COMError
import comtypes.client as client
uia=client.GetModule('UIAutomationCore.dll')
api=client.CreateObject(uia.CUIAutomation,interface=uia.IUIAutomation)
window=api.ElementFromHandle(int(sys.argv[1]))
assert window.CurrentProcessId==int(sys.argv[2])
d.mkdir(exist_ok=True)
index=int(sys.argv[3])
def read():
    items=window.FindAll(uia.TreeScope_Descendants,api.CreateTrueCondition())
    result=[]
    for index in range(items.Length):
        el=items.GetElement(index)
        record=dict(name=el.CurrentName,role=el.CurrentControlType,
            enabled=bool(el.CurrentIsEnabled),focusable=bool(el.CurrentIsKeyboardFocusable),
            description=el.GetCurrentPropertyValue(uia.UIA_FullDescriptionPropertyId),
            landmark=el.GetCurrentPropertyValue(uia.UIA_LandmarkTypePropertyId),
            control=bool(el.CurrentIsControlElement),
            rectWidth=el.CurrentBoundingRectangle.right-el.CurrentBoundingRectangle.left,
            invoke=bool(el.GetCurrentPattern(uia.UIA_InvokePatternId)))
        result.append((el,record))
    return result



case=json.loads((d/'tests.json').read_text(encoding='utf8'))[index]
report=[]
def fetch():
    # A category can unmount its subtree between FindAll and property reads.
    # Retry the snapshot only, never the Invoke action.
    for attempt in range(10):
        try:
            nodes=read()
            break
        except COMError as error:
            if (error.hresult & 0xffffffff)!=0x80040201 or attempt==9:
                raise
            time.sleep(.02)
    assert sum(row['name']=='Workspace' and row['role']==uia.UIA_GroupControlTypeId for _,row in nodes)==1
    return [(el,row) for el,row in nodes if row['role']==uia.UIA_ButtonControlTypeId and row['name'] in names]

names={b['name'] for frame in case['frames'] for b in frame['buttons']}
for frame in case['frames']:
    if frame['action']:
        button=next(el for el,row in fetch() if row['name']==frame['action'])
        button.GetCurrentPattern(uia.UIA_InvokePatternId).QueryInterface(uia.IUIAutomationInvokePattern).Invoke()
    expected=[]
    for button in frame['buttons']:
        context=[]
        if button['current']:
            context.append('Current page')
        if button['expanded'] is not None:
            context.append('Expanded' if button['expanded']=='true' else 'Collapsed')
        expected.append((button['name'],', '.join(context)))
    deadline=time.monotonic()+3
    while True:
        nodes=fetch()
        actual=[(row['name'],row['description']) for _,row in nodes]
        if actual==expected and window.CurrentName.split('/')[2]==frame['events']:
            break
        if time.monotonic()>deadline:
            raise AssertionError((frame['action'],actual,expected,window.CurrentName,frame['events']))
        time.sleep(.04)
    for el,row in nodes:
        assert row['invoke'] and row['enabled'] and row['control'],row
        assert not el.GetCurrentPattern(uia.UIA_TogglePatternId),row
    report.append(dict(action=frame['action'],buttons=[row for _,row in nodes],title=window.CurrentName))
(d/f'native-{index}.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf8')
print('Nav',index,len(report),'states',sum(len(frame['buttons']) for frame in report),'button checks')
