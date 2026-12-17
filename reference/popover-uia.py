from pathlib import Path
import sys,time,json,ctypes
from ctypes import wintypes
user32=ctypes.WinDLL("user32")
user32.SetThreadDpiAwarenessContext.restype=wintypes.HANDLE
assert user32.SetThreadDpiAwarenessContext(ctypes.c_void_p(-4))
d=Path(__file__).resolve().parents[1]/'.local/popover-uia'
sys.path.insert(0,str(d.parent/'announce/python'))
import comtypes.client as client
uia=client.GetModule('UIAutomationCore.dll')
api=client.CreateObject(uia.CUIAutomation,interface=uia.IUIAutomation)
import os,subprocess,uuid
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
            if title.value.startswith('Info/'):found.append((h,*title.value.split('/')[1:]))
        return True
    user32.EnumWindows(visit,0)
    assert len(found)==1,found
    return found[0]
def read(h,pid):
    assert user32.GetWindowLongW(h,-20)&0x08000008==0x08000000
    assert user32.GetForegroundWindow()!=h
    window=api.ElementFromHandle(h)
    assert window.CurrentProcessId==pid
    nodes=window.FindAll(uia.TreeScope_Descendants,api.CreateTrueCondition())
    controls=[nodes.GetElement(i) for i in range(nodes.Length)]
    buttons=[e for e in controls if e.CurrentControlType==uia.UIA_ButtonControlTypeId]
    trigger=next((e for e in buttons if e.CurrentName=='Details'),None)
    panels=[e for e in controls if e.CurrentName=='Options']
    assert len(panels)<=1
    result=dict(trigger=trigger is not None,expanded=False,role='',name='',modal=False,children=[])
    if trigger:
        state=trigger.GetCurrentPropertyValue(uia.UIA_ExpandCollapseExpandCollapseStatePropertyId)
        assert state in (0,1),state
        result['expanded']=state==1
    if panels:
        panel=panels[0]
        assert panel.CurrentAutomationId!='rufluent:modal-dialog'
        result['name']=panel.CurrentName
        result['role']={uia.UIA_GroupControlTypeId:'group',uia.UIA_WindowControlTypeId:'dialog'}.get(panel.CurrentControlType,str(panel.CurrentControlType))
        assert bool(panel.GetCurrentPropertyValue(30174))==(result['role']=='dialog') # UIA_IsDialogPropertyId
        if result['role']=='dialog':
            result['modal']=bool(panel.GetCurrentPattern(uia.UIA_WindowPatternId).QueryInterface(uia.IUIAutomationWindowPattern).CurrentIsModal)
        sub=panel.FindAll(uia.TreeScope_Descendants,api.CreatePropertyCondition(uia.UIA_ControlTypePropertyId,uia.UIA_ButtonControlTypeId))
        result['children']=[sub.GetElement(i).CurrentName for i in range(sub.Length)]
    else:
        assert not any(e.CurrentName in ('Action','Second') for e in buttons)
    return result
tests=json.loads((d/'tests.json').read_text(encoding='utf8'))
assert len(tests)==4 and len({(c['trap'],c['rtl']) for c in tests})==4
assert os.environ['RUFLUENT_BACKGROUND_TEST']=='1'
assert all([s['expanded'] for s in c['steps']]==[False,False,True,False,True,False] for c in tests)
results=[]
for c in tests:
    run=uuid.uuid4().hex
    script=d/f'steps-{run}.txt'
    script.write_text(chr(10).join(s['key'] for s in c['steps']),encoding='utf8')
    child=subprocess.Popen(['.local/text-cargo/debug/popover-lcd.exe','0',str(int(c['rtl'])),'click','normal','medium',str(d),run,str(int(c['trap']))])
    try:
        for i,s in enumerate(c['steps']):
            marker=d/f'ready-{run}-{i}'
            deadline=time.monotonic()+8
            while not marker.exists():
                assert child.poll() is None and time.monotonic()<deadline
                time.sleep(.02)
            h,*_=find(child.pid)
            for attempt in range(12):
                state=read(h,child.pid)
                if dict(key=s['key'],**state)==s:break
                time.sleep(.06)
            else:raise AssertionError((i,s,state))
            results.append(state)
            marker.unlink()
        assert child.wait(timeout=4)==0
    finally:
        if child.poll() is None:child.kill();child.wait()
        script.unlink(missing_ok=True)
(d/'native.json').write_text(json.dumps(results),encoding='utf8')
assert len(results)==24
print('24 UIA trigger states, 8 named surfaces and 16 child buttons passed')
