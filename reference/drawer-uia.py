from pathlib import Path
import sys,time,json,ctypes
from ctypes import wintypes
user32=ctypes.WinDLL("user32")
user32.SetThreadDpiAwarenessContext.restype=wintypes.HANDLE
assert user32.SetThreadDpiAwarenessContext(ctypes.c_void_p(-4))
d=Path(__file__).resolve().parents[1]/'.local/drawer-uia'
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
            if title.value.startswith('Drawer/'):found.append((h,*title.value.split('/')[1:]))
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
    panels=[e for e in controls if e.CurrentControlType in (uia.UIA_WindowControlTypeId,uia.UIA_GroupControlTypeId) and e.CurrentName in ('Settings','Workspace')]
    assert len(panels)<=1
    state=dict(role='',name='',modal=False)
    if panels:
        panel=panels[0]
        assert not (panel.CurrentAutomationId or '').startswith('rufluent:')
        state['name']=panel.CurrentName
        role=panel.GetCurrentPropertyValue(uia.UIA_AriaRolePropertyId)
        state['role']=role
        if panel.CurrentControlType==uia.UIA_WindowControlTypeId:
            assert panel.GetCurrentPropertyValue(30174)
            state['modal']=bool(panel.GetCurrentPattern(uia.UIA_WindowPatternId).QueryInterface(uia.IUIAutomationWindowPattern).CurrentIsModal)
    return state
tests=json.loads((d/'tests.json').read_text(encoding='utf8'))
assert os.environ['RUFLUENT_BACKGROUND_TEST']=='1'
assert len(tests)==10 and len({(c['mode'],c['rtl']) for c in tests})==10
results=[]
for c in tests:
    run=uuid.uuid4().hex
    script=d/f'steps-{run}.txt'
    script.write_text(chr(10).join(('click 40 300' if c['rtl'] else 'click 500 300') if s['key']=='outside' else s['key'] for s in c['steps']),encoding='utf8')
    mode=['modal','alert','non-modal','inline','nav'].index(c['mode'])
    child=subprocess.Popen(['.local/text-cargo/debug/drawer-uia.exe',str(mode),str(int(c['rtl'])),str(d),run])
    try:
        for i,s in enumerate(c['steps']):
            marker=d/f'ready-{run}-{i}'
            deadline=time.monotonic()+8
            while not marker.exists():
                assert child.poll() is None and time.monotonic()<deadline
                time.sleep(.02)
            h,focus,*_=find(child.pid)
            # AccessKit filters GenericContainer. A named UIA group preserves the inline label.
            expected=dict(s)
            if c['mode']=='inline' and s['role']=='generic':
                expected['role']='group'
            for attempt in range(12):
                state=dict(focus=focus,**read(h,child.pid))
                if dict(key=s['key'],**state)==expected:break
                time.sleep(.06)
            else:raise AssertionError((i,s,state))
            results.append(dict(native=state,chrome=s,mode=c['mode'],rtl=c['rtl']))
            marker.unlink()
        assert child.wait(timeout=4)==0
    finally:
        if child.poll() is None:child.kill();child.wait()
        script.unlink(missing_ok=True)
(d/'native.json').write_text(json.dumps(results),encoding='utf8')
assert len(results)==62
print(len(results),'UIA drawer states passed')
