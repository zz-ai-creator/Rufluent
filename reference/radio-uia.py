from pathlib import Path
import sys,time,json,ctypes
from ctypes import wintypes
user32=ctypes.WinDLL("user32")
user32.SetThreadDpiAwarenessContext.restype=wintypes.HANDLE
assert user32.SetThreadDpiAwarenessContext(ctypes.c_void_p(-4))
d=Path(__file__).resolve().parents[1]/'.local/radio-uia'
sys.path.insert(0,str(d.parent/'announce/python'))
from comtypes import COMError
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
            if title.value.startswith('RadioUia/'):found.append((h,*title.value.split('/')[1:]))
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
        rows.append([el.CurrentName,bool(el.CurrentIsEnabled),selected,
            el.GetCurrentPropertyValue(30152),el.GetCurrentPropertyValue(30153)])
    return groups,rows
assert os.environ['RUFLUENT_BACKGROUND_TEST']=='1'
results=[]
for count in [257,4097]:
    tests=json.loads((d.parent/'radio-viewport'/f'react-{count}.json').read_text(encoding='utf8'))
    for rtl in (False,True):
        steps=[s for s in tests if s['rtl']==rtl][:8]
        meta=json.loads((d.parent/'radio-viewport'/f'options-{count}-{str(rtl).lower()}.json').read_text(encoding='utf8'))
        assert len(steps)==8 and len(meta['rows'])==count
        run=uuid.uuid4().hex
        script=d/f'steps-{run}.txt'
        script.write_text(chr(10).join(s['key'] for s in steps),encoding='utf8')
        child=subprocess.Popen(['.local/text-cargo/debug/radio-uia.exe',str(count),str(rtl).lower(),run])
        try:
            for i,state in enumerate(steps):
                marker=d/f'ready-{run}-{i}'
                deadline=time.monotonic()+8
                while not marker.exists():
                    assert child.poll() is None and time.monotonic()<deadline
                    time.sleep(.02)
                def check(active,chosen,changes):
                    for _ in range(24):
                        h,delegated,value,events=find(child.pid)
                        groups,rows=read(h,child.pid)
                        if rows and int(events)==changes and delegated==meta['rows'][active]['label'] and value==chosen and any(row[3]==active+1 for row in rows):
                            break
                        time.sleep(.05)
                    assert int(events)==changes,(events,changes)
                    assert meta['name'] in groups,(groups,meta['name'])
                    assert delegated==meta['rows'][active]['label'] and value==chosen,(delegated,value,active,chosen)
                    positions=[row[3]-1 for row in rows]
                    assert positions==sorted(set(positions)) and 0<len(rows)<=8
                    visible=[j for j in range(count) if -32<j*32-state['top']<160]
                    assert set(visible)<=set(positions),(visible,positions)
                    for row,n in zip(rows,positions):
                        assert 0<=n<count
                        item=meta['rows'][n]
                        assert row==[item['label'],not item['disabled'],item['value']==chosen,n+1,count],(row,item,chosen)
                    results.append([count,rtl,i,delegated,chosen,changes,rows])
                    return h
                h=check(state['index'],state['checked'],i+(2 if i>6 else 0))
                if i==6:
                    read(h,child.pid,meta['rows'][1]['label'])
                    check(1,'1',7)
                    read(h,child.pid,meta['rows'][1]['label'])
                    time.sleep(.08)
                    check(1,'1',7)
                    try:
                        read(h,child.pid,meta['rows'][2]['label'])
                    except COMError as error:
                        # UIA_E_ELEMENTNOTENABLED is also a valid refusal.
                        assert error.hresult & 0xffffffff == 0x80040200,error
                    time.sleep(.08)
                    check(1,'1',7)
                    read(h,child.pid,meta['rows'][0]['label'])
                    check(0,'0',8)
                marker.unlink()
            assert child.wait(timeout=4)==0
        finally:
            if child.poll() is None:child.kill();child.wait()
            script.unlink(missing_ok=True)
        print(count,rtl,'delegation, positions and UIA selection passed')
assert len(results)==48
(d/'native.json').write_text(json.dumps(results),encoding='utf8')
