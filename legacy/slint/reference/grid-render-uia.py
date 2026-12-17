"""Exercise selection through scrolling and model changes with deferred Windows accessibility nodes."""
import ctypes as c
from ctypes import wintypes as w
from pathlib import Path
import os
import subprocess
import sys
import time
import traceback

root=Path(__file__).resolve().parents[1]
out=root/".local/grid-render"
out.mkdir(exist_ok=True)
log=out/"uia.log"
sys.path.insert(0,str(root/"reference"))
os.environ.update(SLINT_BACKEND="winit-skia-software", SLINT_SCALE_FACTOR="1",RUFLUENT_BACKGROUND_TEST="1")


def check(count=256):
    sys.path.insert(0,str(root/".local/announce/python"))
    import comtypes.client as client
    uia=client.GetModule("UIAutomationCore.dll")
    api=client.CreateObject(uia.CUIAutomation,interface=uia.IUIAutomation)
    user=c.WinDLL("user32")
    user.FindWindowW.restype=w.HWND
    cmd=[root/".local/text-cargo/debug/grid-render.exe",str(count),str(count),out/"uia.csv","--uia"]
    command=out/"uia.cmd"
    command.unlink(missing_ok=True)
    def send(value):
        temp=command.with_suffix(".tmp")
        temp.write_text(str(value),encoding="ascii")
        temp.replace(command)
    with log.open("a",encoding="utf8") as stream, subprocess.Popen(cmd,stderr=stream,stdout=stream) as proc:
        try:
            for _ in range(100):
                hwnd=user.FindWindowW(None,"Rufluent selection benchmark")
                if hwnd or proc.poll() is not None:
                    break
                time.sleep(.05)
            assert hwnd and proc.poll() is None
            window=api.ElementFromHandle(hwnd)
            assert window.CurrentProcessId==proc.pid
            grid=window.FindFirst(uia.TreeScope_Descendants,api.CreatePropertyCondition(uia.UIA_AriaRolePropertyId,"grid"))
            assert grid
            pattern=grid.GetCurrentPattern(uia.UIA_SelectionPatternId).QueryInterface(uia.IUIAutomationSelectionPattern)
            selection=pattern.GetCurrentSelection()
            assert selection.Length==count, selection.Length
            if count>256:
                # Move the viewport away from both ends before timing enumeration.
                middle=count//2
                send(middle)
                until=time.monotonic()+8
                while time.monotonic()<until:
                    selection=pattern.GetCurrentSelection()
                    if not selection.GetElement(middle).CurrentIsOffscreen:
                        break
                    time.sleep(.05)
                assert not selection.GetElement(middle).CurrentIsOffscreen
                elapsed=[]
                for _ in range(9):
                    start=time.perf_counter()
                    current=pattern.GetCurrentSelection()
                    elapsed.append((time.perf_counter()-start)*1000)
                    assert current.Length==count
                    for i in [0,middle-1,middle,middle+8,middle+9,count-1]:
                        name=f"File {i}"
                        expected=f"{name} {name} Mia Ready" if middle<=i<middle+9 else name
                        assert current.GetElement(i).CurrentName==expected
                    del current
                print(f"{count} selected UIA rows, median query {sorted(elapsed)[4]:.2f} ms",file=stream)
                return
            last=selection.GetElement(255)
            assert last.CurrentIsOffscreen and last.CurrentName=="File 255", last.CurrentName
            assert not selection.GetElement(0).CurrentIsOffscreen
            print("256 selected rows on first UIA query, including File 255 offscreen",file=stream)
            def wait_for(length,index,name,hidden):
                until=time.monotonic()+4
                while time.monotonic()<until:
                    current=pattern.GetCurrentSelection()
                    if current.Length==length:
                        item=current.GetElement(index)
                        actual=(item.CurrentName,bool(item.CurrentIsOffscreen))
                        if actual==(name if hidden else f"{name} {name} Mia Ready",hidden):
                            return current
                    time.sleep(.06)
                raise AssertionError((length,index,name,hidden,current.Length,
                    [(j,current.GetElement(j).CurrentName) for j in (0,8,9,127,128,255) if j<current.Length]))
            def action(item):
                return item.GetCurrentPattern(uia.UIA_SelectionItemPatternId).QueryInterface(uia.IUIAutomationSelectionItemPattern)
            def verify_order(current,keys):
                assert current.Length==len(keys)
                for index,key in enumerate(keys):
                    item=current.GetElement(index)
                    name=f"File {key}"
                    expected=name if item.CurrentIsOffscreen else f"{name} {name} Mia Ready"
                    assert item.CurrentName==expected,(index,item.CurrentName,expected)
            result=command.with_suffix(".reads")
            result.unlink(missing_ok=True)
            samples=[]
            for pos in (128,32,180,128):
                send(pos)
                current=wait_for(256,pos,f"File {pos}",False)
                send("reads")
                until=time.monotonic()+3
                while not result.exists() and time.monotonic()<until:
                    time.sleep(.01)
                samples.append(int(result.read_text()))
                result.unlink()
            print("Row reads per jump with active UIA:",samples,file=stream,flush=True)
            assert all(0 < reads <= 14 for reads in samples),samples
            verify_order(current,range(256))
            send("disable")
            current=wait_for(256,255,"Unavailable",True)
            assert not current.GetElement(255).CurrentIsEnabled
            send("restore")
            current=wait_for(256,255,"File 255",True)
            assert current.GetElement(255).CurrentIsEnabled
            assert current.GetElement(0).CurrentIsOffscreen
            action(current.GetElement(255)).RemoveFromSelection()
            wait_for(255,254,"File 254",True)
            send("reverse")
            current=wait_for(255,0,"File 254",True)
            verify_order(current,range(254,-1,-1))
            action(current.GetElement(254)).Select()
            wait_for(1,0,"File 0",True)
            send(255)
            wait_for(1,0,"File 0",False)
            send("sparse")
            current=wait_for(128,0,"File 255",True)
            verify_order(current,range(255,0,-2))
            send(128)
            current=wait_for(128,64,"File 127",False)
            verify_order(current,range(255,0,-2))
            print("Scroll, removal, reverse, exclusive selection, reveal and unsorted sparse indices passed",file=stream)
        finally:
            if proc.poll() is None:
                proc.kill()
            proc.wait(timeout=5)


if __name__=="__main__":
    if "--private" in sys.argv:
        try:
            check()
            check(4096)
        except Exception:
            with log.open("a",encoding="utf8") as f:
                traceback.print_exc(file=f)
            raise
    else:
        from hidden_viewer import run_hidden
        log.write_text("",encoding="utf8")
        run_hidden(sys.executable,"-I",__file__,"--private",timeout=40)
        print(log.read_text(encoding="utf8").strip())
