from pathlib import Path
import sys,time,json,ctypes
from ctypes import wintypes
d=Path(__file__).resolve().parents[1]/'.local/toolbar'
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


mode=sys.argv[3]
vertical=mode.startswith('column')
toolbar=named('Format',uia.UIA_ToolBarControlTypeId)
assert toolbar.CurrentOrientation==(2 if vertical else 1),toolbar.CurrentOrientation
frames=json.loads((d/f'{mode}.json').read_text(encoding='utf8'))
assert [f['action'] for f in frames]==['','Italic','Right','Bold','Left']
def snapshot():
    check_background()
    nodes=toolbar.FindAll(uia.TreeScope_Descendants,api.CreateTrueCondition())
    rows=[]
    group=None
    positions=[]
    actions={}
    for i in range(nodes.Length):
        el=nodes.GetElement(i)
        role=el.CurrentControlType
        name=el.CurrentName
        parent=api.RawViewWalker.GetParentElement(el)
        if role==uia.UIA_GroupControlTypeId:
            assert api.CompareElements(parent,toolbar)
            assert el.GetCurrentPropertyValue(uia.UIA_AriaRolePropertyId)=='radiogroup'
            group=el
            rows.append('- radiogroup:')
            continue
        assert api.CompareElements(parent,group if role==uia.UIA_RadioButtonControlTypeId else toolbar)
        bounds=el.CurrentBoundingRectangle
        positions.append(bounds.top+bounds.bottom if vertical else bounds.left+bounds.right)
        if role==uia.UIA_SeparatorControlTypeId:
            assert el.CurrentAutomationId!='rufluent:separator'
            rows.append('- separator')
            continue
        if role==uia.UIA_RadioButtonControlTypeId:
            pattern=el.GetCurrentPattern(uia.UIA_SelectionItemPatternId).QueryInterface(uia.IUIAutomationSelectionItemPattern)
            actions[name]=pattern.Select
            row=f'  - radio "{name}"'+(' [checked]' if pattern.CurrentIsSelected else '')
        else:
            assert role==uia.UIA_ButtonControlTypeId,(name,role)
            row=f'- button "{name}"'
            raw=el.GetCurrentPattern(uia.UIA_TogglePatternId)
            if raw:
                pattern=raw.QueryInterface(uia.IUIAutomationTogglePattern)
                actions[name]=pattern.Toggle
                if pattern.CurrentToggleState==1:row+=' [pressed]'
        if not el.CurrentIsEnabled:row+=' [disabled]'
        rows.append(row)
    assert positions==sorted(set(positions),reverse=mode=='row-rtl'),positions
    return rows,actions

report=[]
for frame in frames:
    expected=[s[2:] for s in frame['tree'].splitlines()[1:]]
    assert len(expected)==9
    if frame['action']:actions[frame['action']]()
    deadline=time.monotonic()+2
    while True:
        actual,actions=snapshot()
        if actual==expected:break
        if time.monotonic()>deadline:raise AssertionError((actual,expected))
        time.sleep(.05)
    report.append(actual)
check_background()
(d/f'windows-{mode}.json').write_text(json.dumps(report,indent=2),encoding='utf8')
print(mode,len(report),'nested toolbar snapshots passed')
