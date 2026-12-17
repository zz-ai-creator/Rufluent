from pathlib import Path
import sys,time,json,ctypes
from ctypes import wintypes
user32=ctypes.WinDLL("user32")
user32.SetThreadDpiAwarenessContext.restype=wintypes.HANDLE
assert user32.SetThreadDpiAwarenessContext(ctypes.c_void_p(-4))
d=Path(__file__).resolve().parents[1]/'.local/rating-display'
sys.path.insert(0,str(d.parent/'announce/python'))
import comtypes.client as client
uia=client.GetModule('UIAutomationCore.dll')
api=client.CreateObject(uia.CUIAutomation,interface=uia.IUIAutomation)
import os
user32.GetForegroundWindow.restype=wintypes.HWND
user32.GetWindowLongW.argtypes=(wintypes.HWND,ctypes.c_int)
h,pid,index=map(int,sys.argv[1:])
assert os.environ["RUFLUENT_BACKGROUND_TEST"]=="1"
assert user32.GetWindowLongW(h,-20)&0x08000008==0x08000000
assert user32.GetForegroundWindow()!=h
window=api.ElementFromHandle(h)
assert window.CurrentProcessId==pid
expected=json.loads((d/"tests.json").read_text(encoding="utf8"))["cases"][index]["names"]
for _ in range(20):
    nodes=window.FindAll(uia.TreeScope_Descendants,api.CreateTrueCondition())
    rows=[nodes.GetElement(i) for i in range(nodes.Length)]
    labels=[el.CurrentName for el in rows if el.CurrentControlType==uia.UIA_ImageControlTypeId]
    if labels==expected:break
    time.sleep(.05)
assert labels==expected,(index,labels,expected)
assert not any(el.CurrentControlType in [uia.UIA_GroupControlTypeId,uia.UIA_RadioButtonControlTypeId] for el in rows)
