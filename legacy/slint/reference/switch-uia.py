from pathlib import Path
import sys,time,json,ctypes
from ctypes import wintypes
user32=ctypes.WinDLL("user32")
user32.SetThreadDpiAwarenessContext.restype=wintypes.HANDLE
assert user32.SetThreadDpiAwarenessContext(ctypes.c_void_p(-4))
checkbox='--checkbox' in sys.argv
kind='checkbox' if checkbox else 'switch'
count,width=(48,768) if checkbox else (24,640)
d=Path(__file__).resolve().parents[1]/'.local'/(kind+'-uia')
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
            if title.value==kind.capitalize()+'Gallery':found.append(h)
        return True
    user32.EnumWindows(visit,0)
    assert len(found)==1,found
    return found[0]
d.mkdir(exist_ok=True)
def read(h,pid,target=None):
    assert user32.GetWindowLongW(h,-20)&0x08000008==0x08000000
    assert user32.GetForegroundWindow()!=h
    window=api.ElementFromHandle(h)
    assert window.CurrentProcessId==pid
    nodes=window.FindAll(uia.TreeScope_Descendants,api.CreateTrueCondition())
    origin=wintypes.POINT()
    assert user32.ClientToScreen(wintypes.HWND(h),ctypes.byref(origin))
    rows=[]
    for i in range(nodes.Length):
        el=nodes.GetElement(i)
        raw=el.GetCurrentPattern(uia.UIA_TogglePatternId)
        if not raw:continue
        if checkbox:assert el.CurrentControlType==uia.UIA_CheckBoxControlTypeId
        toggle=raw.QueryInterface(uia.IUIAutomationTogglePattern)
        if target==len(rows):toggle.Toggle()
        assert el.CurrentName=='Preview',el.CurrentName
        rect=el.CurrentBoundingRectangle
        rows.append([bool(el.CurrentIsEnabled),int(toggle.CurrentToggleState),
            [rect.left-origin.x,rect.top-origin.y,rect.right-rect.left,rect.bottom-rect.top]])
    return rows

assert os.environ['RUFLUENT_BACKGROUND_TEST']=='1'
tests=json.loads((d/'tests.json').read_text(encoding='utf8'))
assert len(tests)==4
assert {(c['wide'],c['rtl']) for c in tests}=={(a,b) for a in (True,False) for b in (True,False)}
if checkbox:
    for case in tests:
        assert [row[1] for row in case['states'][0]['rows']]==[0,1,2]*16
results=[]
for case in tests:
    run=uuid.uuid4().hex
    script=d/f'steps-{run}.txt'
    actions=[s['action'] for s in case['states'] if isinstance(s['action'],str)]
    assert actions==['dpi100','Tab','Space','Tab','Space','dpi125','Space','dpi150','Space','dpi175','Space','dpi200','Space','dpi100']
    last=len(actions)-1
    script.write_text(chr(10).join(actions),encoding='utf8')
    child=subprocess.Popen([f'.local/text-cargo/debug/{kind}-uia.exe',
        str(case['rtl']).lower(),str(case['wide']).lower(),run])
    try:
        for i,step in enumerate(case['states']):
            state=step['rows']
            marker=d/f'ready-{run}-{min(i,last)}'
            deadline=time.monotonic()+8
            while not marker.exists():
                assert child.poll() is None and time.monotonic()<deadline
                time.sleep(.02)
            if i>last:read(find(child.pid),child.pid,step['action'])
            percent=step['percent']
            rect=wintypes.RECT()
            assert user32.GetClientRect(wintypes.HWND(find(child.pid)),ctypes.byref(rect))
            assert (rect.right,rect.bottom)==(width*percent/100,384*percent/100),(percent,rect.right,rect.bottom)
            for _ in range(20):
                rows=read(find(child.pid),child.pid)
                if len(rows)==count and all(a[:2]==b[:2] for a,b in zip(rows,state)):break
                time.sleep(.05)
            assert len(rows)==len(state)==count,rows[:2]
            for j,(a,b) in enumerate(zip(rows,state)):
                assert a[:2]==b[:2] and max(abs(x-y) for x,y in zip(a[2],b[2]))<=0.5,(case['id'],i,j,a,b)
            results.append(rows)
            if i<last or i==len(case['states'])-1:marker.unlink()
        assert child.wait(timeout=4)==0
    finally:
        if child.poll() is None:child.kill();child.wait()
        script.unlink(missing_ok=True)
assert len(results)==64
(d/'native.json').write_text(json.dumps(results,ensure_ascii=False),encoding='utf8')
print(count*len(results),kind,'native bounds and states matched')
