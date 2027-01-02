"""Check an owned Win32 client against its owner and an independent Fluent React frame."""
import argparse
import os
import ctypes as ct
from ctypes import wintypes as wt
import json
from pathlib import Path
import subprocess
import tempfile
import time

from PIL import Image, ImageChops, ImageGrab

from portable_native import BASE, stage_font, validate
from portable_visual import TABLE, TOOLS, fonts
import ruvis_pin


def wait_for(read, description):
    end = time.monotonic() + 15
    while time.monotonic() < end:
        value = read()
        if value:
            return value
        time.sleep(.1)
    raise RuntimeError(description)


def chrome_frames(out, scale):
    if scale in (1, 2):
        return {theme: BASE / f"{theme}-{int(scale)}" / "rest.png" for theme in ("light", "dark")}
    table = {}
    for theme in ("light", "dark"):
        case = TABLE[theme + "-1"]
        table[theme] = dict(case, scale=scale, states=case["states"][:1])
    (out / "request.json").write_text(json.dumps(dict(table=table, fonts=fonts())))
    # Native windows scale Chrome's physical border grid as well as the viewport.
    # Keep the sealed page-only author and its captures intact.
    reference = TOOLS / "reference"
    author = (reference / "portable.cjs").read_text(encoding="utf-8")
    launch = "chromium.launch({"
    if author.count(launch) != 1:
        raise ValueError("Unexpected Chrome launcher in the portable reference")
    desktop = author.replace(launch, launch + f"args:['--force-device-scale-factor={scale}'],")
    (out / "desktop.cjs").write_text(desktop, encoding="utf-8")
    subprocess.run(["node", "-", out], input=desktop.encode(), cwd=reference, check=True)
    return {theme: out / "baseline" / theme / "rest.png" for theme in table}


def compare(frame, ref, path):
    r, g, b = ImageChops.difference(frame, ref).split()
    peak = ImageChops.lighter(ImageChops.lighter(r, g), b)
    peak.save(path)
    return dict(peak=peak.getextrema()[1], over8=sum(peak.histogram()[9:]))


def desktop(binary, out):
    user = ct.windll.user32
    user.SetThreadDpiAwarenessContext(ct.c_void_p(-4))
    user.GetWindow.restype = wt.HWND
    user.GetDpiForWindow.restype = wt.UINT
    report = {}
    with (out / "host.log").open("wb") as log, subprocess.Popen(
        [binary], stdout=log, stderr=subprocess.STDOUT
    ) as proc:
        def find(title):
            matches = []

            @ct.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
            def visit(hwnd, _):
                pid = wt.DWORD()
                user.GetWindowThreadProcessId(hwnd, ct.byref(pid))
                if pid.value == proc.pid and user.IsWindowVisible(hwnd):
                    buf = ct.create_unicode_buffer(128)
                    user.GetWindowTextW(hwnd, buf, len(buf))
                    if buf.value == title:
                        matches.append(hwnd)
                return True

            user.EnumWindows(visit, 0)
            return matches[0] if matches else None

        def click(name):
            script = f"""
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
$root=[Windows.Automation.AutomationElement]::FromHandle([IntPtr]{owner})
$filter=[Windows.Automation.PropertyCondition]::new([Windows.Automation.AutomationElement]::NameProperty,'{name}')
$node=$root.FindFirst([Windows.Automation.TreeScope]::Descendants,$filter)
$node.GetCurrentPattern([Windows.Automation.InvokePattern]::Pattern).Invoke()
"""
            subprocess.run([Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe", "-NoProfile", "-Command", script], check=True)

        try:
            owner = wait_for(lambda: find("Provider owner"), "Owner did not open")
            scale = user.GetDpiForWindow(owner) / 96
            if scale not in (1, 1.25, 1.5, 2):
                raise ValueError(f"No desktop reference at scale {scale}")

            refs = chrome_frames(out, scale)
            time.sleep(.8)
            ImageGrab.grab(window=owner).save(out / "initial.png")
            click("Open")
            child = wait_for(lambda: find("Provider flyout"), "Owned window did not open")
            if user.GetWindow(child, 4) != owner:
                raise ValueError("Wrong Win32 owner")
            if user.GetDpiForWindow(child) != user.GetDpiForWindow(owner):
                raise ValueError("Owner and child require matching DPI for pixel comparison")
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                                r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize") as prefs:
                try:
                    light = winreg.QueryValueEx(prefs, "AppsUseLightTheme")[0]
                except FileNotFoundError:
                    light = 1
            system = "light" if light else "dark"
            sequence = (("dark", None), ("light", "Change"), ("dark", "Change"),
                        ("dark", "Font"), ("dark", "Font"), ("dark", "RTL"), ("dark", "RTL"),
                        (system, "System"))
            for i, (theme, action) in enumerate(sequence):
                if action:
                    click(action)
                time.sleep(.9)
                chrome = Image.open(refs[theme]).convert("RGB")
                rows = {}
                for role, hwnd in (("owner", owner), ("child", child)):
                    frame = ImageGrab.grab(window=hwnd, include_layered_windows=True).convert("RGB")
                    key = f"{i}-{theme}-{role}"
                    frame.save(out / f"{key}.png")
                    if frame.width != chrome.width or frame.height < chrome.height:
                        raise ValueError(f"Unexpected client area {frame.size}")
                    rows[role] = frame.crop((0, 0, *chrome.size))
                if i == 0:
                    original = rows["child"]
                if i == 5:
                    left = (round(24 * scale), round(24 * scale))
                    right = (original.width - left[0] - 1, left[1])
                    if (original.getpixel(left) == original.getpixel(right)
                            or rows["child"].getpixel(right) != original.getpixel(left)
                            or rows["child"].getpixel(left) != original.getpixel(right)):
                        raise ValueError("RTL did not move the primary button to the right")
                report[key] = dict(
                    owner=compare(rows["child"], rows["owner"], out / f"{key}.owner.png"),
                    chrome=None if i in (3, 5) else compare(rows["child"], chrome, out / f"{key}.chrome.png"),
                    fontChanged=original.tobytes() != rows["child"].tobytes() if theme == "dark" and i != 5 else None,
                    rtlChanged=original.tobytes() != rows["child"].tobytes() if i == 5 else None,
                    themeMatched=rows["child"].getpixel((2, 2)) == chrome.getpixel((2, 2)),
                )
        finally:
            if proc.poll() is None:
                proc.terminate()
    (out / "report.json").write_text(json.dumps(report, indent=2))
    print(report)
    return int(any(row["owner"]["peak"] or not row["themeMatched"] or (row["chrome"] and row["chrome"]["over8"])
                   or row["rtlChanged"] is False
                   or (row["fontChanged"] is not None and row["fontChanged"] != (row["chrome"] is None))
                   for row in report.values()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cli", type=Path)
    args = parser.parse_args()
    validate(BASE)
    stage_font()
    Path("target/rust").mkdir(parents=True, exist_ok=True)
    out = Path(tempfile.mkdtemp(dir="target/rust", prefix="provider-desktop-")).resolve()
    print(out, flush=True)
    cmd = [args.cli, "build", "-p", "rufluent-themes", "examples/themes/src/ProviderWindows.rv",
           "--engine", "native", "--json"]
    proc = subprocess.run(cmd, env=ruvis_pin.environment("git"), capture_output=True)
    (out / "build.json").write_bytes(proc.stdout)
    (out / "build.log").write_bytes(proc.stderr)
    proc.check_returncode()
    result = json.loads(proc.stdout)
    binary = Path(result["executable"])
    links = ruvis_pin.check_host(binary, "git", links=True, profile=result.get("hostCache", {}).get("profile"))
    (out / "links.json").write_text(json.dumps(links, indent=2))
    return desktop(binary, out)


if __name__ == "__main__":
    raise SystemExit(main())
