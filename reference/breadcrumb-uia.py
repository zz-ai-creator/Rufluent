from pathlib import Path
import sys,time,json
d=Path(__file__).resolve().parents[1]/'.local/breadcrumb-uia'
sys.path.insert(0,str(d.parent/'announce/python'))
from comtypes import COMError
import comtypes.client as client
uia=client.GetModule('UIAutomationCore.dll')
api=client.CreateObject(uia.CUIAutomation,interface=uia.IUIAutomation)
window=api.ElementFromHandle(int(sys.argv[1]))
assert window.CurrentProcessId==int(sys.argv[2])
d.mkdir(exist_ok=True)
page=sys.argv[3]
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

rtl=sys.argv[4]
source='breadcrumb-icons' if page=='breadcrumb-icons' else 'breadcrumb'
expected=json.loads((d/f'{source}-{rtl}-react.json').read_text(encoding='utf8'))
nodes=read()
groups=[pair for pair in nodes if pair[1]['name'] in ('small','medium','large')]
assert len(groups)==len(expected)==3,groups
report=[]
actions=[]
for (group,meta),ref in zip(groups,expected):
    assert meta['name']==ref['label'] and meta['description']=='Breadcrumb navigation',meta
    descendants=group.FindAll(uia.TreeScope_Descendants,api.CreateTrueCondition())
    assert descendants.Length==len(ref['children']),(meta,descendants.Length)
    buttons=[]
    for index,expect in enumerate(ref['children']):
        el=descendants.GetElement(index)
        row=next(r for other,r in nodes if api.CompareElements(el,other))
        assert row['role']==uia.UIA_ButtonControlTypeId and row['control'] and row['invoke'],row
        assert row['name']==expect['name'] and row['enabled']==expect['enabled'],(row,expect)
        description='Current page' if expect['current']=='page' else 'Link' if expect['link'] else ''
        assert row['description']==description,(row,expect)
        buttons.append(row)
        actions.append((el,row,meta['name']))
    report.append(dict(group=meta,buttons=buttons))
(d/f'{page}-{rtl}.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf8')
log=[]
for el,row,size in actions:
    invoke=el.GetCurrentPattern(uia.UIA_InvokePatternId).QueryInterface(uia.IUIAutomationInvokePattern)
    before=window.CurrentName
    if row['enabled']:
        invoke.Invoke()
        log.append(row['name'])
        target=f"Breadcrumb/{len(log)}/{row['name']}/{size}/"+''.join(log)
        deadline=time.monotonic()+2
        while window.CurrentName!=target and time.monotonic()<deadline:
            time.sleep(.02)
        assert window.CurrentName==target,(target,window.CurrentName)
    else:
        try:
            invoke.Invoke()
        except COMError as error:
            if error.hresult & 0xffffffff != 0x80040200: # UIA_E_ELEMENTNOTENABLED
                raise
        else:
            raise AssertionError('Disabled Invoke unexpectedly accepted')
        assert before==window.CurrentName,row
print(page,rtl,len(actions),'items',len(log),'invocations',len(actions)-len(log),'blocked')
