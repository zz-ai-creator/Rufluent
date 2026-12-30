"""Verify and group repeated high-difference regions in an offline pixel atlas."""
import argparse
import csv
from hashlib import sha256
from html import escape
import json
import os
from pathlib import Path
import tempfile
from urllib.parse import quote

from PIL import Image, ImageChops


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def records(root, name, hashes):
    if digest(root / name) != hashes[name]:
        raise ValueError(f"Changed index: {name}")
    with (root / name).open(encoding="utf-8-sig", newline="") as src:
        yield from csv.DictReader(src)


def measure(web, native, row):
    box = json.loads(row["bounds"])
    x, y, right, bottom = box
    if not (0 <= x < right <= web.width and 0 <= y < bottom <= web.height and web.size == native.size):
        raise ValueError(box)
    a, b = web.crop(box), native.crop(box)
    r, g, blue = ImageChops.difference(a, b).split()
    delta = ImageChops.lighter(ImageChops.lighter(r, g), blue)
    hist = delta.histogram()
    count = sum(hist[9:])
    pixels = a.width * a.height
    peak = delta.getextrema()[1]
    if (pixels, count, pixels - hist[0], peak) != tuple(int(row[k]) for k in ("pixels", "over8", "different", "peak")):
        raise ValueError(f"Region score mismatch: {row}")
    key = sha256(f"{a.width}x{a.height}:".encode() + a.tobytes() + b.tobytes()).hexdigest()
    return dict(key=key, pixels=pixels, over8=count, peak=peak, ratio=count / pixels,
                untilFailure=pixels // 100 + 1 - count, box=box)


def scan(root):
    hashes = {name: h for h, name in (line.split("  ", 1) for line in (root / "SHA256SUMS").read_text().splitlines())}
    jobs = {}
    total = 0
    for row in records(root, "regions.csv", hashes):
        total += 1
        # Review at half of the 1% budget. Keep every original failure, including solid probes.
        if int(row["over8"]) * 200 >= int(row["pixels"]) or row["flagged"] == "True":
            jobs.setdefault(row["id"], []).append(row)
    groups = {}
    for frame in records(root, "frames.csv", hashes):
        name = frame["id"]
        if name not in jobs:
            continue
        images = []
        for side in ("reference", "native"):
            path = (root / frame[side]).resolve()
            if not path.is_relative_to(root) or digest(path) != frame[side + "Sha256"]:
                raise ValueError(f"Changed image: {name}")
            with Image.open(path) as im:
                images.append(im.convert("RGB"))
        for row in jobs.pop(name):
            result = measure(*images, row)
            identity = (name.split("/")[0], row["region"], result["key"])
            item = groups.setdefault(identity, dict(**result, region=row["region"], occurrences=[]))
            item["occurrences"].append(dict(id=name, bounds=json.loads(row["bounds"]),
                                            web=frame["reference"], native=frame["native"],
                                            flagged=row["flagged"] == "True", flatPeak=row["flatPeak"]))
    if jobs:
        raise ValueError(f"Missing frames: {list(jobs)[:3]}")
    items = sorted(groups.values(), key=lambda x: -x["ratio"])
    return dict(scanned=total, selected=sum(len(i["occurrences"]) for i in items), unique=len(items), items=items)


def render(root, out, result):
    page = ["""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>Rufluent 局部像素复核</title>
<style>body{font:15px/1.6 system-ui;color:#202837;background:#f3f6fa;max-width:1060px;margin:36px auto;padding:0 16px}
article{background:white;padding:20px;margin:16px 0;border-radius:12px}h2{font-size:17px;margin:0}
a{color:#055ca8}.pair{display:flex;gap:20px;overflow:auto;padding:12px 0}
.crop{display:block;overflow:hidden;position:relative}img{position:absolute;image-rendering:pixelated}
summary{cursor:pointer}small{color:#405469}li{overflow-wrap:anywhere}</style><h1>局部像素复核</h1>"""]
    page.append(f"共 {result['scanned']:,} 个区域，选出 {result['selected']:,} 条，合并为 {result['unique']:,} 对。"
                "<p>展示通道差超过 8 的像素占比达到 0.5% 的区域及全部局部失败。原比例门槛仍为超过 1%。"
                "同组、同名、同尺寸且两侧 RGB 均相同才合并。点击图像查看原帧。</p>")

    def url(name):
        return quote(Path(os.path.relpath(root / name, out)).as_posix(), safe="/")

    for item in result["items"]:
        rows = item["occurrences"]
        x, y, right, bottom = item["box"]
        w, h = right - x, bottom - y
        scale = max(1, min(6, 430 // w, 300 // h))
        page.append(f'<article><small>{escape(rows[0]["id"])}</small><h2>{escape(item["region"])}</h2>'
                    f'{item["over8"]} / {item["pixels"]} · {item["ratio"]:.4%} · 峰差 {item["peak"]} · '
                    f'{scale}× 显示<div class="pair">')
        for key, label in (("web", "Chrome"), ("native", "Rufluent")):
            link = url(rows[0][key])
            page.append(f'<div>{label}<a class="crop" href="{link}" style="width:{w*scale}px;height:{h*scale}px">'
                        f'<img loading="lazy" alt="{label}" src="{link}" style="left:{-x*scale}px;top:{-y*scale}px;'
                        f'transform-origin:0 0;transform:scale({scale})"></a></div>')
        page.append(f'</div><details><summary>原始记录 · {len(rows)} 条</summary><ul>')
        for r in rows:
            page.append(f'<li>{escape(r["id"])} {r["bounds"]} · <a href="{url(r["web"])}">Chrome</a> · '
                        f'<a href="{url(r["native"])}">Rufluent</a> · {"超限" if r["flagged"] else "通过"}</li>')
        page.append("</ul></details></article>")
    (out / "index.html").write_text("\n".join(page) + "</html>", encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("atlas", type=Path)
    root = parser.parse_args().atlas.resolve()
    result = scan(root)
    target = Path("target/rust").resolve()
    target.mkdir(parents=True, exist_ok=True)
    out = Path(tempfile.mkdtemp(prefix="pixel-review-", dir=target))
    render(root, out, result)
    (out / "report.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf8")
    print(out)
    print(result["scanned"], result["selected"], result["unique"])
    raise SystemExit(int(any(r["flagged"] for i in result["items"] for r in i["occurrences"])))
