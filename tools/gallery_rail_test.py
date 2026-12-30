"""Exercise rail gap boundaries on copies of an existing Gallery matrix."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from PIL import Image


def check_gaps(source, reference):
    if not __debug__:
        raise RuntimeError("Enable assertions")
    with tempfile.TemporaryDirectory(dir="target/rust") as directory:
        root = Path(directory)
        inventory = json.loads((source / "report.json").read_bytes())
        expected = set()
        for mode, views in inventory.items():
            regions = mode + ".regions.json"
            frames = json.loads((source / regions).read_bytes())
            for view in views:
                name = f"{mode}-{view}.png"
                dest = root / name
                limit = {"form": 1, "dialog": 8, "popover": 8}.get(view)
                if limit is None:
                    dest.hardlink_to(source / name)
                    continue
                exceed = mode.endswith("-2")
                if exceed:
                    expected.add(f"{mode}/{view}")
                # Verify the original before updating the two digests on the test copy.
                assert hashlib.sha256((source / name).read_bytes()).hexdigest() == views[view] == frames[name]["sha256"]
                with Image.open(source / name) as image:
                    r, *other = image.getpixel((0, 0))
                    delta = limit + int(exceed)
                    image.putpixel((0, 0), (r + delta if r < 128 else r - delta, *other))
                    image.save(dest)
                digest = hashlib.sha256(dest.read_bytes()).hexdigest()
                views[view] = frames[name]["sha256"] = digest
            (root / regions).write_text(json.dumps(frames), encoding="utf8")
        (root / "report.json").write_text(json.dumps(inventory), encoding="utf8")
        assert len(expected) == 6
        result = subprocess.run([sys.executable, "-B", Path(__file__).with_name("gallery_rail.py"),
                                 root, reference], stdout=subprocess.PIPE, text=True)
        print(result.stdout)
        assert result.returncode == 1
        out = Path(result.stdout.splitlines()[0])
        gaps = json.loads((out / "gaps.json").read_bytes())
        assert {key for key, row in gaps.items() if row["failed"]} == expected
        assert not any(row["issues"] for row in json.loads((out / "report.json").read_bytes()).values())


if __name__ == "__main__":
    check_gaps(*map(Path, sys.argv[1:]))
