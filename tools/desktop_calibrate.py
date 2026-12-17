"""Calibrate the external UIA client on a disposable WPF fixture, never on release samples."""
import json
import os
from pathlib import Path
import subprocess
import time

from desktop_uia import build, root


def run():
    probe = build()
    framework = Path(os.environ["WINDIR"]) / "Microsoft.NET/Framework64/v4.0.30319"
    fixture = root / "calibration.exe"
    refs = ["PresentationCore","PresentationFramework","WindowsBase","UIAutomationTypes"]
    subprocess.run([str(framework/"csc.exe"), "/nologo", "/target:winexe", "/out:"+str(fixture),
                    "/r:System.Xaml.dll", *["/r:"+str(framework/"WPF"/(name+".dll")) for name in refs],
                    str(Path("tools/desktop/ProbeFixture.cs"))], check=True, timeout=30)
    for mode in ("inspect","wrong-name","exercise"):
        process = subprocess.Popen([str(fixture)] + (["negative"] if mode=="wrong-name" else []))
        try:
            time.sleep(0.15)
            result = subprocess.run([str(probe),str(process.pid),mode],capture_output=True,timeout=42)
            data = json.loads(result.stdout)
            (root / ("calibration-"+mode+".json")).write_bytes((json.dumps(data,indent=2)+"\n").encode())
            print(mode,data["results"],data["errors"],flush=True)
            if mode=="wrong-name":
                if result.returncode!=1 or "searchEdit" not in data["errors"]:
                    raise ValueError("Missing bad-name rejection")
            elif result.returncode!=0:
                raise ValueError("Failed calibration " + mode)
        finally:
            if process.poll() is None:
                process.terminate()
                process.wait(timeout=5)


if __name__ == "__main__":
    run()
