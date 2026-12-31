"""Author and verify the Fluent v9 button/label reference in one browser batch."""
import argparse
import json
import shutil
import re
from pathlib import Path
import subprocess
import tempfile
import time

from visual_contract import FAMILY, FONT, digest, seal, verify

TOOLS = Path(__file__).resolve().parent
WORK = TOOLS.parent / "target" / "portable-visual"
BASE = TOOLS / "visual" / "controls"
SOURCES = ["reference/" + name for name in (
    "package.json", "package-lock.json", "portable.jsx", "portable.cjs", "stable.cjs")]
STATES = [
    dict(id="rest", actions=[], focus=-1, pressed=False),
    dict(id="hover", actions=[dict(move=[40, 32])], focus=-1, pressed=False),
    dict(id="focus", actions=[dict(move=[4, 4]), dict(key="Tab")], focus=0, pressed=False),
    dict(id="pin", actions=[dict(key="Tab"), dict(key="Space")], focus=1, pressed=True),
]
TABLE = {f"{theme}-{scale}": dict(theme=theme, scale=scale, width=416, height=64, states=STATES)
         for theme in ("light", "dark") for scale in (1, 2)}


def fonts():
    return {FAMILY: digest(TOOLS / FONT)}


def identity(chrome):
    return dict(chrome=chrome, profile="headless-reduce-en-US", platform="win32", fonts=fonts())


def generate():
    import sys
    if sys.platform != "win32":
        raise RuntimeError("The current Chrome authoring profile requires Windows")
    WORK.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(dir=WORK))
    print(folder, flush=True)
    started = time.monotonic()
    (folder / "request.json").write_text(json.dumps(dict(table=TABLE, fonts=fonts())), encoding="utf8")
    subprocess.run(["node", "portable.cjs", folder], cwd=TOOLS / "reference", check=True)
    observed = json.loads((folder / "observed.json").read_bytes())
    root = folder / "baseline"
    shutil.copyfile(folder / "observed.json", root / "observed.json")
    seal(root, TOOLS, SOURCES, TABLE, identity(observed["chrome"]), ["observed.json"])
    print("seconds", round(time.monotonic() - started, 2))
    return root


def validate(root):
    observed = json.loads((root / "observed.json").read_bytes())
    browser = observed["chrome"]
    if not re.fullmatch(r"159\.\d+\.\d+\.\d+", browser):
        raise ValueError("Unreviewed Chrome version")
    result = verify(root, TOOLS, SOURCES, TABLE, identity(browser), ["observed.json"])
    for key, case in TABLE.items():
        for state in case["states"]:
            frame = observed["observations"][key][state["id"]]
            name = f"{key}/{state['id']}.png"
            if frame["samples"] != [result["files"][name]] * 5:
                raise ValueError(f"Unstable reference {name}")
            rows = frame["controls"]
            if [row["text"] for row in rows] != ["Create", "Pin", "Delete", "Project"]:
                raise ValueError(f"Unexpected content {name}")
            for i, row in enumerate(rows):
                if not 0 < row["textWidth"] <= row["box"][2]:
                    raise ValueError(f"Invalid text advance {name}")
                x, y, width, height = row["box"]
                if not (0 <= x < x + width <= case["width"] and 0 <= y < y + height <= case["height"]):
                    raise ValueError(f"Clipped control {name}")
                font = row["font"]
                if (not font["isCustomFont"] or font["familyName"] != FAMILY
                        or not font["postScriptName"].startswith("InterVariable-") or font["glyphCount"] <= 0):
                    raise ValueError(f"Font fallback {name}")
                if (row["focused"] != (i == state["focus"]) or row["disabled"] != (i == 2)
                        or (i == 1 and row["pressed"] != str(state["pressed"]).lower())):
                    raise ValueError(f"Control state changed {name}")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["generate", "verify", "replace", "remove"])
    parser.add_argument("--reviewed-sha")
    parser.add_argument("--candidate", type=Path)
    args = parser.parse_args()
    if args.command == "generate" and args.candidate:
        parser.error("generate always uses a new staging directory")
    root = generate() if args.command == "generate" else args.candidate or BASE
    if args.command == "remove":
        if args.candidate or BASE.is_symlink() or digest(BASE / "manifest.json") != args.reviewed_sha:
            parser.error("remove requires the current tracked manifest digest")
        WORK.mkdir(parents=True, exist_ok=True)
        backup = Path(tempfile.mkdtemp(dir=WORK))
        BASE.rename(backup / "removed")
        print("Archived at", backup)
        return
    result = validate(root)
    sha = digest(root / "manifest.json")
    print(sha, len(result["files"]) - 1, "frames", sum((root / p).stat().st_size for p in result["files"]), "bytes")
    if args.command == "replace":
        if not args.candidate or not root.resolve().is_relative_to(WORK.resolve()) or args.reviewed_sha != sha:
            parser.error("replace requires the reviewed staging manifest digest")
        if BASE.exists():
            parser.error("Archive the current baseline with remove before replacement")
        shutil.copytree(root, BASE)
        validate(BASE)


if __name__ == "__main__":
    main()
