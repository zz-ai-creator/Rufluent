from pathlib import Path
import sys,time,json,ctypes
from ctypes import wintypes
user32=ctypes.WinDLL("user32")
user32.SetThreadDpiAwarenessContext.restype=wintypes.HANDLE
assert user32.SetThreadDpiAwarenessContext(ctypes.c_void_p(-4))
d=Path(__file__).resolve().parents[1]/'.local/tabs-uia'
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
            if title.value.startswith('TabsUia/'):found.append((h,*title.value.split('/')[1:]))
        return True
    user32.EnumWindows(visit,0)
    assert len(found)==1,found
    return found[0]
def read(h,pid,select=None):
    assert user32.GetWindowLongW(h,-20)&0x08000008==0x08000000
    assert user32.GetForegroundWindow()!=h
    window=api.ElementFromHandle(h)
    assert window.CurrentProcessId==pid
    nodes=window.FindAll(uia.TreeScope_Descendants,api.CreateTrueCondition())
    tabs=[]
    labels=[]
    for i in range(nodes.Length):
        el=nodes.GetElement(i)
        if el.CurrentControlType==uia.UIA_TabControlTypeId:
            labels.append(el.CurrentName)
            group=el.CurrentBoundingRectangle
        if el.CurrentControlType!=uia.UIA_TabItemControlTypeId:continue
        raw=el.GetCurrentPattern(uia.UIA_SelectionItemPatternId)
        if select and el.CurrentName==select:
            raw.QueryInterface(uia.IUIAutomationSelectionItemPattern).Select()
        selected=bool(raw.QueryInterface(uia.IUIAutomationSelectionItemPattern).CurrentIsSelected) if raw else None
        r=el.CurrentBoundingRectangle
        box=[r.left-group.left,r.top-group.top,r.right-group.left,r.bottom-group.top]
        tabs.append(dict(box=box,name=el.CurrentName,enabled=bool(el.CurrentIsEnabled),selected=selected,focus=bool(el.CurrentHasKeyboardFocus)))
    return labels,tabs
tests=json.loads((d/'tests.json').read_text(encoding='utf8'))
assert len(tests)==8 and len({(c['rtl'],c['vertical'],c['auto']) for c in tests})==8
assert os.environ['RUFLUENT_BACKGROUND_TEST']=='1'
results=[]
for c in tests:
    run=uuid.uuid4().hex
    script=d/f'steps-{run}.txt'
    script.write_text(chr(10).join(s['key'] for s in c['steps']),encoding='utf8')
    args=[str(int(c[k])) for k in ('rtl','vertical','auto')]
    child=subprocess.Popen(['.local/text-cargo/debug/tabs-uia.exe',*args,run])
    try:
        for i,s in enumerate(c['steps']):
            marker=d/f'ready-{run}-{i}'
            deadline=time.monotonic()+8
            while not marker.exists():
                assert child.poll() is None and time.monotonic()<deadline
                time.sleep(.02)
            h,delegated,pos,size=find(child.pid)
            for attempt in range(12):
                labels,tabs=read(h,child.pid)
                if len(tabs)==4:break
                time.sleep(.06)
            results.append([args,s['key'],labels,tabs,delegated,int(pos),int(size)])
            if i==7:
                read(h,child.pid,'A')
                for _ in range(20):
                    time.sleep(.04)
                    _,updated=read(h,child.pid)
                    if [x['name'] for x in updated if x['selected']]==['A']:break
                else:raise AssertionError(('Select A',updated))
            marker.unlink()
        assert child.wait(timeout=4)==0
    finally:
        if child.poll() is None:child.kill();child.wait()
        script.unlink(missing_ok=True)
(d/'native.json').write_text(json.dumps(results),encoding='utf8')

assert len(results)==64
for index,(_,key,labels,tabs,delegated,pos,size) in enumerate(results):
    c=tests[index//8]
    s=c['steps'][index%8]
    assert key==s['key'] and labels==[s['label']]==['Pages']
    assert [t['name'] for t in tabs]==[t['name'] for t in s['tabs']]==list('ABCD')
    assert len(s['boxes'])==4
    for t,baseline,box in zip(tabs,s['tabs'],s['boxes']):
        # UIA quantizes the origin and size separately. Compare each metric
        # directly rather than accumulating both errors on the trailing edge.
        for axis in (0,1):
            rect=t['box']
            assert abs(rect[axis]-box[axis])<=1,(index,t,box)
            assert abs((rect[axis+2]-rect[axis])-(box[axis+2]-box[axis]))<=1,(index,t,box)
        if baseline['selected']:
            axis=int(c['vertical'])
            assert abs(pos-box[axis])<=1 and abs(pos+size-box[axis+2])<=1,(index,pos,size,box)
        assert t['enabled']==baseline['enabled']
        assert t['selected']==(baseline['selected'] if baseline['enabled'] else None),(index,t,baseline)
    assert delegated==next((t['name'] for t in s['tabs'] if t['focus']),''),(index,delegated,s)
print('64 UIA groups, 256 tab states and bounds, 64 indicator targets, 64 Slint focus delegates and 8 UIA Select operations passed')
