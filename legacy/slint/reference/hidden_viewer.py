"""Run native Slint snapshot probes on a private, never activated Windows desktop."""
import ctypes as c
from ctypes import wintypes as w
from pathlib import Path
import os
import subprocess
import uuid

class Startup(c.Structure):
    _fields_ = [('size', w.DWORD), ('reserved', w.LPWSTR), ('desktop', w.LPWSTR),
                ('title', w.LPWSTR), ('fields', w.DWORD * 8), ('show', w.WORD),
                ('length', w.WORD), ('data', c.c_void_p), ('stdio', w.HANDLE * 3)]

class Process(c.Structure):
    _fields_ = [('process', w.HANDLE), ('thread', w.HANDLE), ('pid', w.DWORD), ('tid', w.DWORD)]

def run_hidden(executable, *arguments, timeout=20):
    viewer = Path(executable).resolve(strict=True)
    args = [str(viewer), *map(str, arguments)]
    if os.name != 'nt':
        subprocess.run(args, check=True, timeout=timeout)
        return
    user = c.WinDLL('user32', use_last_error=True)
    kernel = c.WinDLL('kernel32', use_last_error=True)
    user.CreateDesktopW.restype = w.HANDLE
    name = 'Rufluent-' + uuid.uuid4().hex
    desktop = user.CreateDesktopW(name, None, None, 0, 0x01ff, None)
    if not desktop:
        raise c.WinError(c.get_last_error())
    try:
        info, proc = Startup(), Process()
        info.size, info.desktop = c.sizeof(info), name
        command = c.create_unicode_buffer(subprocess.list2cmdline(args))
        if not kernel.CreateProcessW(str(viewer), command, None, None, False, 0x08000000,
                                     None, None, c.byref(info), c.byref(proc)):
            raise c.WinError(c.get_last_error())
        handle = w.HANDLE(proc.process)
        try:
            if kernel.WaitForSingleObject(handle, int(timeout*1000)) != 0:
                kernel.TerminateProcess(handle, 1)
                raise TimeoutError(viewer)
            code = w.DWORD()
            if not kernel.GetExitCodeProcess(handle, c.byref(code)):
                raise c.WinError(c.get_last_error())
            if code.value:
                raise subprocess.CalledProcessError(code.value, args)
        finally:
            kernel.CloseHandle(w.HANDLE(proc.thread))
            kernel.CloseHandle(handle)
    finally:
        user.CloseDesktop(w.HANDLE(desktop))
