"""Compare Field live regions and editor descriptions on an isolated Windows desktop."""
import ctypes as c
from ctypes import wintypes as w
import json
from pathlib import Path
import subprocess
import sys
import time
import traceback

root = Path(__file__).resolve().parents[1]
out = root / ".local/field-associations"
log = out / "native.log"
sys.path.insert(0, str(root / "reference"))


def capture():
    sys.path.insert(0, str(root / ".local/announce/python"))
    import comtypes.client as client
    uia = client.GetModule("UIAutomationCore.dll")
    api = client.CreateObject(uia.CUIAutomation, interface=uia.IUIAutomation)
    user = c.WinDLL("user32")
    user.FindWindowW.restype = w.HWND
    rows = json.loads((out / "updates.json").read_text(encoding="utf8"))
    data = out / "steps.json"
    steps = [dict(r["update"], present="message" in r["update"]) for r in rows]
    data.write_text(json.dumps({"steps":steps}), encoding="utf8")
    cmd = [root / ".local/bin/slint-viewer.exe", "--edition", "1.19", "--backend",
           "winit-skia-software", "--style", "fluent", "--load-data", data, root / "verify/field-uia.slint"]
    with open(log,"a",encoding="utf8") as stream, subprocess.Popen(cmd, cwd=root, stderr=stream, stdout=stream) as proc:
        try:
            for _ in range(100):
                hwnd = user.FindWindowW(None, "Field UIA probe")
                if hwnd or proc.poll() is not None:
                    break
                time.sleep(.05)
            assert hwnd and proc.poll() is None
            window = api.ElementFromHandle(hwnd)
            assert window.CurrentProcessId == proc.pid
            time.sleep(.6)
            cache = api.CreateCacheRequest()
            for prop in (uia.UIA_NamePropertyId, uia.UIA_ControlTypePropertyId,
                         uia.UIA_FullDescriptionPropertyId, uia.UIA_LiveSettingPropertyId):
                cache.AddProperty(prop)
            def nodes():
                group = window.FindAllBuildCache(uia.TreeScope_Descendants,api.CreateTrueCondition(),cache)
                return [group.GetElement(i) for i in range(group.Length)]
            report = [None]*len(rows)
            end = time.monotonic()+150
            for i in range(12):
                assert time.monotonic()<end, i
                deadline = time.monotonic() + 2
                while True:
                    elements = nodes()
                    button = next((n for n in elements if n.CachedControlType == uia.UIA_ButtonControlTypeId
                                   and n.CachedName == f"Step {i}"), None)
                    if button:
                        break
                    assert time.monotonic() < deadline, i
                    time.sleep(.01)
                names = [n.CachedName for n in elements if n.CachedControlType == uia.UIA_TextControlTypeId]
                positions = [k for k,n in enumerate(elements) if n.CachedControlType == uia.UIA_EditControlTypeId]
                assert len(positions) == 10, positions
                for pos,stop in zip(positions,positions[1:]+[len(elements)]):
                    editor = elements[pos]
                    group = int(editor.CachedName.split()[-1])
                    index = 12 * group + i
                    row = rows[index]
                    text = [n for n in elements[pos+1:stop] if n.CachedControlType == uia.UIA_TextControlTypeId]
                    live = [(n.CachedName,n.GetCachedPropertyValue(uia.UIA_LiveSettingPropertyId))
                            for n in text if n.GetCachedPropertyValue(uia.UIA_LiveSettingPropertyId)]
                    message = row["update"].get("message", "")
                    actual = [editor.CachedName,editor.GetCachedPropertyValue(uia.UIA_FullDescriptionPropertyId) or "",
                              names.count(editor.CachedName),live]
                    expected = [f"Name {group}",row["dom"][0],1,[(message,2)] if row["dom"][3] else []]
                    if actual != expected:
                        print(index,actual,expected,file=stream,flush=True)
                    report[index] = dict(actual=actual,expected=expected)
                if i+1 < 12:
                    button.GetCurrentPattern(uia.UIA_InvokePatternId).QueryInterface(uia.IUIAutomationInvokePattern).Invoke()
            (out/"windows.json").write_text(json.dumps(report,indent=2),encoding="utf8")
            errors = sum(r["actual"] != r["expected"] for r in report)
            print(len(report),"Windows accessibility snapshots",errors,"differences",file=stream)
            assert len(report)==120 and errors==0
        finally:
            if proc.poll() is None:
                proc.kill()
            proc.wait(timeout=5)


if __name__ == "__main__":
    if "--private" in sys.argv:
        try:
            capture()
        except Exception:
            with log.open("a",encoding="utf8") as stream:
                traceback.print_exc(file=stream)
            raise
    else:
        from hidden_viewer import run_hidden
        log.write_text("",encoding="utf8")
        run_hidden(sys.executable, "-I", __file__, "--private", timeout=180)
