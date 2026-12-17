from pathlib import Path
import sys,time,json,ctypes
from ctypes import wintypes
user32=ctypes.WinDLL("user32")
user32.SetThreadDpiAwarenessContext.restype=wintypes.HANDLE
assert user32.SetThreadDpiAwarenessContext(ctypes.c_void_p(-4))
d=Path(__file__).resolve().parents[1]/'.local/rating-uia'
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
            title=ctypes.create_unicode_buffer(user32.GetWindowTextLengthW(wintypes.HWND(h))+1)
            user32.GetWindowTextW(wintypes.HWND(h),title,len(title))
            if title.value.startswith('RatingUia/'):found.append((h,*title.value.split('/')[1:]))
        return True
    user32.EnumWindows(visit,0)
    assert len(found)==1,found
    return found[0]
d.mkdir(exist_ok=True)
def read(h,pid,select=None):
    assert user32.GetWindowLongW(h,-20)&0x08000008==0x08000000
    assert user32.GetForegroundWindow()!=h
    window=api.ElementFromHandle(h)
    assert window.CurrentProcessId==pid
    nodes=window.FindAll(uia.TreeScope_Descendants,api.CreateTrueCondition())
    origin=wintypes.POINT()
    assert user32.ClientToScreen(wintypes.HWND(h),ctypes.byref(origin))
    rows=[]
    groups=[]
    for i in range(nodes.Length):
        el=nodes.GetElement(i)
        if el.CurrentControlType==uia.UIA_GroupControlTypeId:groups.append(el.CurrentName)
        if el.CurrentControlType!=uia.UIA_RadioButtonControlTypeId:continue
        raw=el.GetCurrentPattern(uia.UIA_SelectionItemPatternId)
        if select==el.CurrentName:
            raw.QueryInterface(uia.IUIAutomationSelectionItemPattern).Select()
        selected=bool(raw.QueryInterface(uia.IUIAutomationSelectionItemPattern).CurrentIsSelected) if raw else None
        rect=el.CurrentBoundingRectangle
        box=[rect.left-origin.x,rect.top-origin.y,rect.right-rect.left,rect.bottom-rect.top]
        rows.append([el.CurrentName,bool(el.CurrentIsEnabled),selected,
            el.GetCurrentPropertyValue(30152),el.GetCurrentPropertyValue(30153),box])
    return groups,rows
assert os.environ['RUFLUENT_BACKGROUND_TEST']=='1'
tests=json.loads((d/'tests.json').read_text(encoding='utf8'))
assert len(tests)==8
assert len({(c["rtl"],c["controlled"],c["wrapped"]) for c in tests})==8
results=[]
for c in tests:
    run=uuid.uuid4().hex
    script=d/f'steps-{run}.txt'
    actions=[s['action'] for s in c['steps'] if not s['action'].startswith('select ')]
    last=len(actions)-1
    script.write_text(chr(10).join(actions),encoding='utf8')
    child=subprocess.Popen(['.local/text-cargo/debug/rating-uia.exe',str(c['rtl']).lower(),str(c['controlled']).lower(),str(c['wrapped']).lower(),run])
    try:
        for i,state in enumerate(c['steps']):
            marker=d/f'ready-{run}-{min(i,last)}'
            deadline=time.monotonic()+8
            while not marker.exists():
                assert child.poll() is None and time.monotonic()<deadline
                time.sleep(.02)
            if state['action'].startswith('select '):
                h,_,_=find(child.pid)
                read(h,child.pid,state['action'][7:])
                time.sleep(.1)
            for _ in range(24):
                h,delegated,events=find(child.pid)
                groups,rows=read(h,child.pid)
                if len(rows)==14 and delegated==state['focused'] and events==state['events']:break
                time.sleep(.05)
            assert groups==state['groups'],groups
            assert (delegated,events)==(state['focused'],state['events']),(i,delegated,events,state)
            assert len(rows)==14
            for j,(native,react) in enumerate(zip(rows,state['rows'])):
                expected=react[:3]+[j+1 if j<10 else j-9,10 if j<10 else 4,react[4]]
                assert native==expected,(i,j,native,expected)
            results.append([delegated,events,rows])
            if i<last or i==len(c["steps"])-1:marker.unlink()
        assert child.wait(timeout=4)==0
    finally:
        if child.poll() is None:child.kill();child.wait()
        script.unlink(missing_ok=True)
    print(c['rtl'],c['controlled'],c['wrapped'],'rating trace matched')
assert len(results)==104
(d/'native.json').write_text(json.dumps(results,ensure_ascii=False),encoding='utf8')
