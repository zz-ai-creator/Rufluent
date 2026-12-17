from pathlib import Path
import sys,time,json,ctypes
from ctypes import wintypes
user32=ctypes.WinDLL("user32")
user32.SetThreadDpiAwarenessContext.restype=wintypes.HANDLE
assert user32.SetThreadDpiAwarenessContext(ctypes.c_void_p(-4))
d=Path(__file__).resolve().parents[1]/'.local/spin-uia'
sys.path.insert(0,str(d.parent/'announce/python'))
import comtypes.client as client
from comtypes import COMError
uia=client.GetModule('UIAutomationCore.dll')
api=client.CreateObject(uia.CUIAutomation,interface=uia.IUIAutomation)
import os,subprocess
user32.GetForegroundWindow.restype=wintypes.HWND
user32.GetWindowLongW.argtypes=(wintypes.HWND,ctypes.c_int)
def find(pid):
    found=[]
    @ctypes.WINFUNCTYPE(wintypes.BOOL,wintypes.HWND,wintypes.LPARAM)
    def visit(h,_):
        p=wintypes.DWORD()
        user32.GetWindowThreadProcessId(wintypes.HWND(h),ctypes.byref(p))
        if p.value==pid and user32.IsWindowVisible(wintypes.HWND(h)):
            title=ctypes.create_unicode_buffer(100)
            user32.GetWindowTextW(wintypes.HWND(h),title,100)
            if title.value.startswith(('Spin/','Value/')):found.append((h,*title.value.split('/')[1:]))
        return True
    user32.EnumWindows(visit,0)
    if not found:return (None,)
    return found[0]
def read(h,pid):
    assert user32.GetWindowLongW(h,-20)&0x08000008==0x08000000
    assert user32.GetForegroundWindow()!=h
    window=api.ElementFromHandle(h)
    assert window.CurrentProcessId==pid
    nodes=window.FindAll(uia.TreeScope_Descendants,api.CreateTrueCondition())
    controls=[nodes.GetElement(i) for i in range(nodes.Length)]
    return controls

def pattern(el,name):
    raw=el.GetCurrentPattern(getattr(uia,'UIA_'+name+'PatternId'))
    return raw.QueryInterface(getattr(uia,'IUIAutomation'+name+'Pattern')) if raw else None

assert os.environ['RUFLUENT_BACKGROUND_TEST']=='1'
from contextlib import contextmanager

@contextmanager
def fixture(*args):
    app=subprocess.Popen([d.parent/'text-cargo/debug/spin-uia.exe',*args],creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        for _ in range(60):
            time.sleep(.1)
            h=find(app.pid)[0]
            if h:break
        assert h
        read(h,app.pid)
        time.sleep(.6)
        yield app,h
    finally:
        if app.poll() is None:app.terminate()
        app.wait(timeout=5)

with fixture() as (app,h):
    controls=read(h,app.pid)
    refs=json.loads((d/'tests.json').read_text(encoding='utf8'))
    groups=[e for e in controls if e.CurrentControlType==uia.UIA_SpinnerControlTypeId]
    assert len(groups)==len(refs)==32
    assert not any(e.CurrentControlType==uia.UIA_EditControlTypeId for e in controls)
    for el,ref in zip(groups,refs):
        r=pattern(el,'RangeValue')
        assert r and pattern(el,'Value')
        children=el.FindAll(uia.TreeScope_Children,api.CreateTrueCondition())
        buttons=[children.GetElement(i) for i in range(children.Length)]
        assert all(pattern(b,'Invoke') for b in buttons),[(b.CurrentControlType,b.CurrentName,b.CurrentIsControlElement) for b in buttons]
        actual=dict(name=el.CurrentName,enabled=bool(el.CurrentIsEnabled),readonly=bool(r.CurrentIsReadOnly),
                    range=[r.CurrentValue,r.CurrentMinimum,r.CurrentMaximum,r.CurrentSmallChange],
                    buttons=[[b.CurrentName,bool(b.CurrentIsEnabled)] for b in buttons])
        assert actual==ref,(actual,ref)
    def expect(value):
        for _ in range(30):
            time.sleep(.04)
            if pattern(groups[0],'RangeValue').CurrentValue==value:return
        raise AssertionError((value,pattern(groups[0],'RangeValue').CurrentValue))
    pattern(groups[0],'RangeValue').SetValue(2.5)
    expect(2.5)
    children=groups[0].FindAll(uia.TreeScope_Children,api.CreateTrueCondition())
    for i,value in enumerate([2.75,2.5]):
        pattern(children.GetElement(i),'Invoke').Invoke()
        expect(value)
    for i in (8,12):
        try:
            pattern(groups[i],'RangeValue').SetValue(3)
        except COMError:
            pass
        time.sleep(.15)
        assert pattern(groups[i],'RangeValue').CurrentValue==refs[i]['range'][0]
    read(h,app.pid)
    print('32 SpinButtons, 64 buttons, range set and both invokes passed')

with fixture('values') as (app,h):
    states=json.loads((d/'values.json').read_text(encoding='utf8'))
    assert len(states)==6
    for index,refs in zip([None,1,3,4,4,7],states):
        if index is not None:
            children=groups[index].FindAll(uia.TreeScope_Children,api.CreateTrueCondition())
            pattern(children.GetElement(0),'Invoke').Invoke()
            time.sleep(.2)
        groups=[e for e in read(h,app.pid) if e.CurrentControlType==uia.UIA_SpinnerControlTypeId]
        assert len(groups)==len(refs)==8
        for el,ref in zip(groups,refs):
            r=pattern(el,'RangeValue')
            v=pattern(el,'Value')
            now,lo,hi=ref['range']
            assert el.CurrentName==ref['name']
            assert v and (v.CurrentValue or '')==ref['text'],(ref,v.CurrentValue if v else None)
            if now is None:
                assert not r,ref
            else:
                assert r and r.CurrentValue==now,ref
                assert (r.CurrentMinimum==lo if lo is not None else r.CurrentMinimum<=-1e29)
                assert (r.CurrentMaximum==hi if hi is not None else r.CurrentMaximum>=1e29)
    print('48 empty, formatted and unbounded states passed')

with fixture("editors") as (app,h):
    def editors():
        return [e for e in read(h,app.pid) if e.CurrentControlType==uia.UIA_EditControlTypeId]
    fields=editors()
    assert [e.CurrentName for e in fields]==["Name","Notes","Locked","Secret"],[e.CurrentName for e in fields]
    for index,expected in enumerate(["Alpha","Beta","Gamma"]):
        value=pattern(fields[index],"Value")
        assert value and value.CurrentValue==expected,(index,value.CurrentValue if value else None)
        assert bool(value.CurrentIsReadOnly)==(index==2)
        if index<2:
            value.SetValue("项目 Alpha")
            time.sleep(.15)
            assert pattern(editors()[index],"Value").CurrentValue=="项目 Alpha"
    secret=pattern(fields[3],"Value")
    assert fields[3].CurrentIsPassword
    masked=(secret.CurrentValue or "") if secret else ""
    assert not masked or set(masked)<=set("●•*"),[hex(ord(c)) for c in set(masked)]
    print("Single-line, multiline, read-only and password editor UIA checks passed")
