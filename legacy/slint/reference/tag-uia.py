from pathlib import Path
import sys,time,json,ctypes
from ctypes import wintypes
d=Path(__file__).resolve().parents[1]/'.local/tag-mixed'
sys.path.insert(0,str(d.parent/'announce/python'))
import comtypes.client as client
uia=client.GetModule('UIAutomationCore.dll')
api=client.CreateObject(uia.CUIAutomation,interface=uia.IUIAutomation)
window=api.ElementFromHandle(int(sys.argv[1]))
assert window.CurrentProcessId==int(sys.argv[2])
hwnd=wintypes.HWND(int(sys.argv[1]))
user32=ctypes.WinDLL("user32")
user32.GetForegroundWindow.restype=wintypes.HWND
user32.GetWindowLongW.argtypes=(wintypes.HWND,ctypes.c_int)
def check_background():
    style=user32.GetWindowLongW(hwnd,-20)
    assert style & 0x08000008 == 0x08000000,hex(style)
    assert user32.GetForegroundWindow()!=hwnd.value,'UIA activated the validation window'

check_background()
def named(name,role):
    el=window.FindFirst(uia.TreeScope_Descendants,api.CreatePropertyCondition(uia.UIA_NamePropertyId,name))
    assert el and el.CurrentControlType==role,(name,el.CurrentControlType if el else None)
    assert el.CurrentAutomationId!='rufluent:toolbar'
    return el

if sys.argv[3]=='roles':
    toolbar=named('Commands',uia.UIA_ToolBarControlTypeId)
    save=toolbar.FindFirst(uia.TreeScope_Descendants,api.CreatePropertyCondition(uia.UIA_NamePropertyId,'Save'))
    assert save and save.CurrentControlType==uia.UIA_ButtonControlTypeId
    invoke=save.GetCurrentPattern(uia.UIA_InvokePatternId).QueryInterface(uia.IUIAutomationInvokePattern)
    assert window.CurrentName=='Calls 0',window.CurrentName
    invoke.Invoke()
    deadline=time.monotonic()+2
    while window.CurrentName=='Calls 0' and time.monotonic()<deadline:
        time.sleep(.05)
    assert window.CurrentName=='Calls 1',window.CurrentName
    assert named('Section',uia.UIA_GroupControlTypeId).CurrentAutomationId=='section-1'
    check_background()
    print('Toolbar command, ordinary group role and ID passed')
    sys.exit(0)
group=named('Mixed',uia.UIA_ToolBarControlTypeId)
def read():
    check_background()
    nodes=group.FindAll(uia.TreeScope_Descendants,api.CreateTrueCondition())
    actual=[dict(name=group.CurrentName,role='toolbar',disabled=not group.CurrentIsEnabled,pressed=None)]
    toggles={}
    centers=[]
    for i in range(nodes.Length):
        el=nodes.GetElement(i)
        role=el.CurrentControlType
        if role not in (uia.UIA_ButtonControlTypeId,uia.UIA_GroupControlTypeId):continue
        bounds=el.CurrentBoundingRectangle
        assert bounds.right>bounds.left and bounds.bottom>bounds.top
        centers.append((bounds.left+bounds.right)/2)
        raw=el.GetCurrentPattern(uia.UIA_TogglePatternId)
        pressed=None
        if raw:
            toggle=raw.QueryInterface(uia.IUIAutomationTogglePattern)
            toggles[el.CurrentName]=toggle
            assert toggle.CurrentToggleState in (0,1)
            pressed=bool(toggle.CurrentToggleState)
        actual.append(dict(name=el.CurrentName,role='button' if role==uia.UIA_ButtonControlTypeId else 'group',
                           disabled=not el.CurrentIsEnabled,pressed=pressed))
    assert len(set(centers))==len(centers)
    assert centers==sorted(centers,reverse=mode.endswith('-rtl')),centers
    return actual,toggles

mode=sys.argv[3]
frames=json.loads((d/f'{mode}.json').read_text(encoding='utf8'))
assert [f['action'] for f in frames]==(['','c','e','f','c'] if mode.startswith('selectable') else [''])
report=[]
for frame in frames:
    expected=frame['result']
    assert len(expected)==9 and expected[0]['role']=='toolbar'
    if frame['action']:
        toggles[frame['action']].Toggle()
    deadline=time.monotonic()+2
    while True:
        actual,toggles=read()
        if actual==expected:break
        if time.monotonic()>deadline:
            raise AssertionError(ascii([(a,b) for a,b in zip(actual,expected) if a!=b])+' length '+str(len(actual)))
        time.sleep(.05)
    report.append(actual)
check_background()
(d/f'windows-{mode}.json').write_text(json.dumps(report,indent=2),encoding='utf8')
print(mode,len(report),'ordered snapshots passed, native toolbar')
