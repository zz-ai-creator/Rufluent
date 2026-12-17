from pathlib import Path
import sys,time,json,ctypes
from ctypes import wintypes
d=Path(__file__).resolve().parents[1]/'.local/toggle-uia'
sys.path.insert(0,str(d.parent/'announce/python'))
import comtypes.client as client
from comtypes import COMError
uia=client.GetModule('UIAutomationCore.dll')
api=client.CreateObject(uia.CUIAutomation,interface=uia.IUIAutomation)
window=api.ElementFromHandle(int(sys.argv[1]))
assert window.CurrentProcessId==int(sys.argv[2])
mode=sys.argv[4]
assert mode in ('native','viewer')
if mode=='native':d=d/'native'
d.mkdir(parents=True,exist_ok=True)
page=sys.argv[3]
count=48 if page=='checkbox' else 24
columns=6 if page=='checkbox' else 4
hwnd=wintypes.HWND(int(sys.argv[1]))
user32=ctypes.WinDLL("user32")
user32.GetForegroundWindow.restype=wintypes.HWND
user32.GetWindowLongW.argtypes=(wintypes.HWND,ctypes.c_int)
def check_background():
    if mode!='native':return
    style=user32.GetWindowLongW(hwnd,-20)
    assert style & 0x08000008 == 0x08000000,hex(style)
    assert user32.GetForegroundWindow()!=hwnd.value,'UIA activated the validation window'
def read():
    check_background()
    result=window.FindAll(uia.TreeScope_Descendants,api.CreateTrueCondition())
    controls=[]
    for i in range(result.Length):
        el=result.GetElement(i)
        if el.CurrentName!='Preview':continue
        raw=el.GetCurrentPattern(uia.UIA_TogglePatternId)
        if not raw:continue
        pattern=raw.QueryInterface(uia.IUIAutomationTogglePattern)
        controls.append((pattern,dict(enabled=bool(el.CurrentIsEnabled),name=el.CurrentName,
                         state=pattern.CurrentToggleState,description=el.GetCurrentPropertyValue(uia.UIA_FullDescriptionPropertyId),role=el.CurrentControlType)))
    return controls
def wait_until(test):
    start=time.monotonic()
    while True:
        nodes=read()
        if test(nodes):return nodes
        if time.monotonic()-start>3:raise AssertionError([r for _,r in nodes[:6]])
        time.sleep(.08)
nodes=wait_until(lambda nodes:len(nodes)==count)
report=[r for _,r in nodes]
(d/f'{page}-initial.json').write_text(json.dumps(report,indent=2),encoding='utf8')
for i,row in enumerate(report):
    assert row['role']==(uia.UIA_CheckBoxControlTypeId if page=='checkbox' else uia.UIA_ButtonControlTypeId)
    assert row['enabled']==(i%columns<columns//2),(i,row)
    if page=='checkbox' and i%3==2:
        assert row['description']=='Partially checked',(i,row)
        assert row['state']==(2 if mode=='native' else 0),(i,row)
    else:
        assert row['state']==int(i%(columns//2)==1),(i,row)
actions=0
for i in range(count):
    if not report[i]['enabled']:
        before=[r.copy() for _,r in nodes]
        try:
            nodes[i][0].Toggle()
        except COMError as error:
            # UIA_E_ELEMENTNOTENABLED is a valid rejection of this request.
            if error.hresult & 0xffffffff != 0x80040200:raise
        time.sleep(.1)
        nodes=read()
        assert [r for _,r in nodes]==before,('Disabled Toggle changed the page',i)
        continue
    actions+=1
    nodes[i][0].Toggle()
    report[i]['state']=int(report[i]['state']!=1)
    nodes=wait_until(lambda items:[r['state'] for _,r in items]==[r['state'] for r in report])
    if page=='checkbox' and i%3==2:
        assert nodes[i][1]['description']!='Partially checked',(i,nodes[i][1])
(d/f'{page}-changed.json').write_text(json.dumps([r for _,r in nodes],indent=2),encoding='utf8')
print(page,len(nodes),'toggle states,',actions,'enabled actions,',count-actions,'disabled actions unchanged')
