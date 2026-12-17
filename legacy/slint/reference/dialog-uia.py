from pathlib import Path
import sys,time,json,ctypes
from ctypes import wintypes
user32=ctypes.WinDLL("user32")
user32.SetThreadDpiAwarenessContext.restype=wintypes.HANDLE
assert user32.SetThreadDpiAwarenessContext(ctypes.c_void_p(-4))
d=Path(__file__).resolve().parents[1]/'.local/dialog-uia'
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
            if title.value.startswith('Dialog/'):found.append((h,*title.value.split('/')[1:]))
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
    panels=[e for e in controls if e.CurrentControlType==uia.UIA_WindowControlTypeId]
    assert len(panels)<=1
    result=dict(role='',name='',description='',modal=False,children=[])
    if not panels:
        assert not any(e.CurrentName in ('Save','Cancel','Save changes?') for e in controls)
        return result
    panel=panels[0]
    assert not (panel.CurrentAutomationId or '').startswith('rufluent:')
    assert panel.GetCurrentPropertyValue(30174)
    result['name']=panel.CurrentName
    result['description']=panel.GetCurrentPropertyValue(30159) or '' # UIA_FullDescriptionPropertyId
    result['role']=panel.GetCurrentPropertyValue(uia.UIA_AriaRolePropertyId)
    result['modal']=bool(panel.GetCurrentPattern(uia.UIA_WindowPatternId).QueryInterface(uia.IUIAutomationWindowPattern).CurrentIsModal)
    def walk(parent):
        sub=parent.FindAll(uia.TreeScope_Children,api.CreateTrueCondition())
        for i in range(sub.Length):
            el=sub.GetElement(i)
            kind={uia.UIA_ButtonControlTypeId:'button',uia.UIA_TextControlTypeId:'StaticText'}.get(el.CurrentControlType)
            if kind:result['children'].append([kind,el.CurrentName])
            if kind!='button':walk(el)
    walk(panel)
    return result
tests=json.loads((d/'tests.json').read_text(encoding='utf8'))
assert os.environ['RUFLUENT_BACKGROUND_TEST']=='1'
assert len(tests)==12 and len({(c['mode'],c['rtl'],c['keep']) for c in tests})==12
results=[]
for c in tests:
    run=uuid.uuid4().hex
    script=d/f'steps-{run}.txt'
    script.write_text(chr(10).join(s['key'] for s in c['steps']),encoding='utf8')
    mode=['modal','alert','non-modal'].index(c['mode'])
    child=subprocess.Popen(['.local/text-cargo/debug/dialog-uia.exe',str(mode),str(int(c['rtl'])),str(int(c['keep'])),str(d),run])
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
assert len(results)==72
print(len(results),'UIA dialog states passed')
