"""Produce asymmetric test patterns with a deliberate package name collision."""
from pathlib import Path
import struct
import zlib


def chunk(tag, payload):
    return struct.pack(">I", len(payload)) + tag + payload + struct.pack(">I", zlib.crc32(tag + payload))


def bands(path, colors):
    path.parent.mkdir(parents=True, exist_ok=True)
    row = b"\0" + b"".join(bytes.fromhex(color) * 16 for color in colors)
    header = struct.pack(">IIBBBBB", 64, 24, 8, 2, 0, 0, 0)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) +
                     chunk(b"IDAT", zlib.compress(row * 24)) + chunk(b"IEND", b""))


if __name__ == "__main__":
    root = Path("examples/images")
    palette = ["d13438", "107c10", "0078d4", "ffb900"]
    bands(root / "assets/bands.png", palette)
    bands(root / "assets/other.png", palette[::-1])
    bands(root / "kit/assets/bands.png", palette[2:] + palette[:2])
    (root / "assets/broken.png").write_bytes(b"Invalid image fixture\n")
