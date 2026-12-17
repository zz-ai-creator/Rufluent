"""Read dynamic Skeleton busy state from Windows UI Automation on a private desktop."""
import ctypes as c
from ctypes import wintypes as w
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import traceback

root = Path(__file__).resolve().parents[1]
out = root / ".local/skeleton-uia"
out.mkdir(exist_ok=True)
sys.path.insert(0, str(root / "reference"))
log = out / "probe.log"


def capture():
    sys.path.insert(0, str(root / ".local/announce/python"))
    from comtypes import COMError
    import comtypes.client as client
    uia = client.GetModule("UIAutomationCore.dll")
    api = client.CreateObject(uia.CUIAutomation, interface=uia.IUIAutomation)
    user = c.WinDLL("user32")
    user.FindWindowW.restype = w.HWND
    exe = root / ".local/text-cargo/debug/skeleton-uia.exe"
    rows = []
    ranges = []
    spinners = []
    with log.open("a", encoding="utf8") as stream, subprocess.Popen(
        [exe], cwd=root, stderr=stream, stdout=stream
    ) as proc:
        try:
            for _ in range(100):
                hwnd = user.FindWindowW(None, "Rufluent Skeleton UIA")
                if hwnd or proc.poll() is not None:
                    break
                time.sleep(.05)
            assert hwnd and proc.poll() is None
            window = api.ElementFromHandle(hwnd)
            assert window.CurrentProcessId == proc.pid
            cache = api.CreateCacheRequest()
            for prop in (uia.UIA_NamePropertyId, uia.UIA_ControlTypePropertyId,
                         uia.UIA_AriaPropertiesPropertyId, uia.UIA_AutomationIdPropertyId):
                cache.AddProperty(prop)
            for step in range(7):
                busy = step % 2 == 0
                deadline = time.monotonic() + 4
                while True:
                    try:
                        items = window.FindAllBuildCache(uia.TreeScope_Descendants, api.CreateTrueCondition(), cache)
                        nodes = {el.CachedName: el for el in (items.GetElement(i) for i in range(items.Length))
                                 if el.CachedControlType in (uia.UIA_ProgressBarControlTypeId, uia.UIA_ButtonControlTypeId)}
                        states = {}
                        for name in ("Initial", "Default", "Upload"):
                            if name not in nodes:
                                continue
                            el = nodes[name]
                            assert el.CachedControlType == uia.UIA_ProgressBarControlTypeId
                            assert "rufluent:" not in el.CachedAutomationId
                            props = el.GetCachedPropertyValue(uia.UIA_AriaPropertiesPropertyId) or ""
                            states[name] = "busy=true" in props.split(";")
                        expected = [ "Fallback", "Loading", "Fallback", "Loading", "Fallback", None, "Loading" ][step]
                        present = next((name for name in ("Loading", "Fallback") if name in nodes), None)
                    except COMError as error:
                        # UIA_E_ELEMENTNOTAVAILABLE during removal invalidates this snapshot.
                        if error.hresult & 0xffffffff != 0x80040201 or time.monotonic() >= deadline:
                            raise
                        time.sleep(.05)
                        continue
                    if states == {"Initial": busy, "Default": True, "Upload": False} and present == expected:
                        break
                    assert time.monotonic() < deadline, (states, list(nodes), busy)
                    time.sleep(.05)
                elements = [items.GetElement(i) for i in range(items.Length)]
                matching = [n for n in elements if n.CachedName in ("Loading", "Fallback")]
                assert len(matching) == int(step != 5), (step, [n.CachedName for n in elements])
                if matching:
                    spinner = matching[0]
                    assert spinner.CachedControlType == uia.UIA_ProgressBarControlTypeId
                    assert not spinner.GetCurrentPattern(uia.UIA_RangeValuePatternId)
                    assert spinner.GetCurrentPropertyValue(uia.UIA_FullDescriptionPropertyId) == "Please wait"
                spinners.append(matching[0].CachedName if matching else None)
                rows.append(states)
                bar = nodes["Upload"]
                pattern = bar.GetCurrentPattern(uia.UIA_RangeValuePatternId)
                value = None
                if pattern:
                    numeric = pattern.QueryInterface(uia.IUIAutomationRangeValuePattern)
                    assert numeric.CurrentIsReadOnly, "Progress must be read-only"
                    value = [numeric.CurrentMinimum, numeric.CurrentMaximum, numeric.CurrentValue]
                assert not bar.GetCurrentPattern(uia.UIA_ValuePatternId), "Unexpected text Value pattern"
                ranges.append(dict(value=value,
                                   description=bar.GetCurrentPropertyValue(uia.UIA_FullDescriptionPropertyId)))
                if step < 6:
                    pattern = nodes["Toggle"].GetCurrentPattern(uia.UIA_InvokePatternId)
                    pattern.QueryInterface(uia.IUIAutomationInvokePattern).Invoke()
        finally:
            if proc.poll() is None:
                proc.kill()
            proc.wait(timeout=5)
    (out / "spinners.json").write_text(json.dumps(spinners), encoding="utf8")
    (out / "ranges.json").write_text(json.dumps(ranges), encoding="utf8")
    (out / "states.json").write_text(json.dumps(rows, indent=2), encoding="utf8")


if __name__ == "__main__":
    if "--private" in sys.argv:
        try:
            capture()
        except Exception:
            with log.open("a", encoding="utf8") as stream:
                traceback.print_exc(file=stream)
            raise
    else:
        from hidden_viewer import run_hidden
        subprocess.run([sys.executable, "-I", "tools/windows-lcd.py"], cwd=root, check=True)
        subprocess.run(["cargo", "build", "--locked", "--bin", "skeleton-uia",
                        "--features", "slint/accessibility", "--manifest-path",
                        "verify/text-lcd/Cargo.toml", "--target-dir", ".local/text-cargo"],
                       cwd=root, check=True, timeout=210)
        os.environ.update(RUFLUENT_BACKGROUND_TEST="1", SLINT_BACKEND="winit-skia-software")
        log.write_text("", encoding="utf8")
        run_hidden(sys.executable, "-I", __file__, "--private", timeout=30)
        subprocess.run(["node", "reference/spinner-delay.cjs", "--uia"], cwd=root, check=True, timeout=35)
        subprocess.run(["node", "reference/skeleton-context.cjs", "--uia"], cwd=root, check=True, timeout=35)
