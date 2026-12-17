from pathlib import Path
import sys,time,json,ctypes,os
from ctypes import wintypes
d=Path(__file__).resolve().parents[1]/'.local/combo-uia'
sys.path.insert(0,str(d.parent/'announce/python'))
import comtypes.client as client
from comtypes import COMError
uia=client.GetModule('UIAutomationCore.dll')
api=client.CreateObject(uia.CUIAutomation,interface=uia.IUIAutomation)
window=api.ElementFromHandle(int(sys.argv[1]))
assert window.CurrentProcessId==int(sys.argv[2])
d.mkdir(exist_ok=True)
page=sys.argv[3]

user32=ctypes.WinDLL('user32')
user32.GetForegroundWindow.restype=wintypes.HWND
h=wintypes.HWND(int(sys.argv[1]))
assert os.environ['RUFLUENT_BACKGROUND_TEST']=='1'
def read():
    assert user32.GetForegroundWindow()!=h.value
    assert user32.GetWindowLongW(h,-20)&0x08000008==0x08000000
    # AccessKit replaces the initial HWND provider when UIA first attaches.
    window=api.ElementFromHandle(h.value)
    assert window.CurrentProcessId==int(sys.argv[2])
    nodes=window.FindAll(uia.TreeScope_Descendants,api.CreateTrueCondition())
    return [nodes.GetElement(i) for i in range(nodes.Length)]
def pattern(el,name):
    raw=el.GetCurrentPattern(getattr(uia,'UIA_'+name+'PatternId'))
    return raw.QueryInterface(getattr(uia,'IUIAutomation'+name+'Pattern')) if raw else None
tests=json.loads((d/(sys.argv[4]+'.json')).read_text(encoding='utf8'))
if page=='restricted':
    for _ in range(40):
        boxes=[el for el in read() if el.CurrentControlType==uia.UIA_ComboBoxControlTypeId]
        if len(boxes)==2:break
        time.sleep(.06)
    assert len(boxes)==2
    for box,(name,value,enabled,readonly) in zip(boxes,tests['restricted']):
        v=pattern(box,'Value')
        assert box.CurrentName==name and bool(box.CurrentIsEnabled)==enabled
        assert v.CurrentValue==value and bool(v.CurrentIsReadOnly)==readonly
        try:v.SetValue('拒绝')
        except COMError:pass
        time.sleep(.15)
        assert v.CurrentValue==value
        if not enabled:
            expand=pattern(box,'ExpandCollapse')
            try:expand.Expand()
            except COMError:pass
            time.sleep(.15)
            assert not expand.CurrentExpandCollapseState
    print(page,sys.argv[4],'readonly and disabled passed')
    sys.exit(0)
names=['Files'] if page=='combobox' else ['Stage','Stages']
def check(name,step):
    expected={k:v for k,v in tests[name][step].items() if k in ('value','open','options')}
    for _ in range(35):
        time.sleep(.06)
        nodes=read()
        boxes={el.CurrentName:el for el in nodes if el.CurrentControlType==uia.UIA_ComboBoxControlTypeId}
        if set(boxes)!=set(names):
            actual=[(x.CurrentName,x.CurrentControlType) for x in nodes]
            continue
        box=boxes[name]
        assert not any(el.CurrentControlType==uia.UIA_EditControlTypeId and el.CurrentName==name for el in nodes)
        assert bool(pattern(box,'Value').CurrentIsReadOnly)==(name!='Files')
        expand=pattern(box,'ExpandCollapse')
        rows=[el for el in nodes if el.CurrentControlType in (uia.UIA_ListItemControlTypeId,uia.UIA_MenuItemControlTypeId,uia.UIA_CheckBoxControlTypeId) and el.CurrentName in ['Design','Review','Archive','Assets','Export','Publish']]
        options=[]
        for el in rows:
            select=pattern(el,'SelectionItem')
            toggle=pattern(el,'Toggle')
            checked=bool(toggle.CurrentToggleState if toggle else select and select.CurrentIsSelected)
            options.append([el.CurrentName,bool(el.CurrentIsEnabled),checked])
        actual=dict(open=bool(expand.CurrentExpandCollapseState),value=pattern(box,'Value').CurrentValue or '',options=options)
        if actual==expected:
            if expected['open']:
                role=uia.UIA_MenuControlTypeId if name=='Stages' else uia.UIA_ListControlTypeId
                assert any(el.CurrentControlType==role and el.CurrentName==name for el in nodes)
                if name=='Stages':
                    assert all(el.GetCurrentPropertyValue(uia.UIA_AriaRolePropertyId)=='menuitemcheckbox' for el in rows)
            return expand,rows
    raise AssertionError((name,step,actual,expected))
for name in names:
    expand,_=check(name,0)
    expand.Expand()
    _,rows=check(name,1)
    assert not rows[1].CurrentIsEnabled
    try:
        if name=='Stages':pattern(rows[1],'Toggle').Toggle()
        else:pattern(rows[1],'Invoke').Invoke()
    except COMError:
        pass
    _,rows=check(name,1)
    select=pattern(rows[2],'SelectionItem')
    if name=='Stages':pattern(rows[2],'Toggle').Toggle()
    else:select.Select()
    expand,_=check(name,2)
    if not tests[name][2]['open']:expand.Expand()
    expand,_=check(name,3)
    expand.Collapse()
    check(name,4)
    def write(text):
        el=next(e for e in read() if e.CurrentControlType==uia.UIA_ComboBoxControlTypeId and e.CurrentName==name)
        pattern(el,'Value').SetValue(text)
    if name=='Files':
        for i,state in enumerate(tests[name][5:],5):
            if 'text' in state:write(state['text'])
            elif 'expand' in state:expand.Expand()
            elif 'collapse' in state:expand.Collapse()
            expand,_=check(name,i)
    else:
        try:write('blocked')
        except COMError:pass
        check(name,4)
        if name=='Stage':
            clear=next(el for el in read() if el.CurrentName=='Clear selection')
            assert clear.CurrentControlType==uia.UIA_ButtonControlTypeId and clear.CurrentIsKeyboardFocusable
            pattern(clear,'Invoke').Invoke()
            check(name,5)
            assert not any(el.CurrentName=='Clear selection' for el in read())
print(page,sys.argv[4],sum(len(tests[n]) for n in names),'states passed')
