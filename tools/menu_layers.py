"""Cross-check Chrome layer decisions against persisted menu screenshots."""
import hashlib
from html import escape
import os
from urllib.parse import quote
import json
import math
import sys
import tempfile
from collections import Counter
from pathlib import Path

from PIL import Image, ImageChops

if not __debug__:
    raise RuntimeError("Enable assertions")


def read(path):
    return json.loads(path.read_bytes())


def timeline(path):
    marks, snapshots = {}, []
    # Chrome emits one event per line. Retain only the active document layers.
    with path.open("rb") as stream:
        for line in stream:
            if b"menu-captured-" not in line and b"LayerTreeHostImpl:snapshot" not in line:
                continue
            event = json.loads(line.strip().rstrip(b","))
            if event["name"].startswith("menu-captured-"):
                key = event["name"].removeprefix("menu-captured-")
                assert key not in marks
                marks[key] = event["ts"]
            if event["name"] != "LayerTreeHostImpl:snapshot":
                continue
            tree = event["args"].get("snapshot", {}).get("active_tree", {})
            layers = tree.get("layers", [])
            if any("LayoutView #document" in item.get("layer_name", "") for item in layers):
                snapshots.append((event["ts"], {str(item["layer_id"]): item for item in layers}))
    return marks, sorted(snapshots, key=lambda pair: pair[0])


def chroma(im):
    r, g, b = im.split()
    delta = ImageChops.lighter(ImageChops.difference(r, g), ImageChops.difference(g, b))
    return sum(delta.histogram()[1:])


def compare(mode, web, native, case):
    scale = int(mode[-1])
    reference = read(web / f"{mode}.json")
    assert reference["version"] == "9.75.0"
    states = {s["name"]: s for s in reference["states"]}
    records = read(web / f"{mode}.layers.json")
    marks, snapshots = timeline(web / f"{mode}.trace.json")
    assert len(records) == len(marks) == 9 and set(marks) == {r["name"] for r in records}
    previous = -1
    for record in records:
        name = record["name"]
        state = states[name]
        ts, active = next(pair for pair in reversed(snapshots) if pair[0] <= marks[name])
        assert ts > previous, (mode, name, "stale compositor snapshot")
        previous = marks[name]
        file = f"{mode}-{name}.png"
        assert state["frames"] == [hashlib.sha256((web / file).read_bytes()).hexdigest()] * 5
        a, b = (Image.open(root / file).convert("RGB") for root in (web, native))
        assert a.size == b.size == (400 * scale, 320 * scale)
        r, g, blue = ImageChops.difference(a, b).split()
        delta = ImageChops.lighter(r, ImageChops.lighter(g, blue))
        lines = []
        for chunk in record["chunks"]:
            layer = active[chunk["layerId"]]
            assert all(layer["bounds"][k] == chunk[k] for k in ("width", "height"))
            for y in chunk["baselines"]:
                lines.append((y, layer, chunk["compositingReasonIds"]))
        # These six single-line labels share the same panel-local baseline origin.
        rows = sorted(record["rows"], key=lambda item: item["box"]["top"])
        assert len(rows) == len(lines) == len({line[0] for line in lines}) == 6
        offsets = []
        for row, (y, layer, reasons) in zip(rows, sorted(lines)):
            label, box = row["label"], row["box"]
            offsets.append(box["top"] - y)
            cell, = [node for node in state["rows"] if node["name"] == label]
            x, top, w, h = (cell[k] for k in ("x", "y", "width", "height"))
            assert top <= box["top"] < box["bottom"] <= top + h
            rect = tuple(round(v * scale) for v in (x-4, top-4, x+w+4, top+h+4))
            region = delta.crop(rect)
            hist = region.histogram()
            count = sum(hist[9:])
            assert [sum(hist[1:]), count, region.getextrema()[1]] == case["regions"][name][label][:3]
            text = tuple(math.floor(box[k]*scale)-1 for k in ("left", "top")) + tuple(
                math.ceil(box[k]*scale)+1 for k in ("right", "bottom"))
            yield dict(mode=mode, state=name, label=label, layer=layer["layer_id"], text=text,
                       baseline=y, opaque=layer["contents_opaque"], reasons=reasons,
                       lcd=layer["lcd_text_disallowed_reason"], webChroma=chroma(a.crop(text)),
                       nativeChroma=chroma(b.crop(text)), over8=count,
                       textOver8=sum(delta.crop(text).histogram()[9:]),
                       failed=count*100 > region.width*region.height)
        assert max(offsets)-min(offsets) < 1


def review(rows, out, web, native):
    """Show enlarged crops from the same frames, without rerendering the fixture."""
    page = ["""<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<title>Rufluent · 菜单文字图层</title>
<style>body{font:15px system-ui;background:#f4f6fa;color:#192d43;margin:2rem}
main{max-width:1040px;margin:auto}article{background:white;padding:14px;margin:8px 0;
border-left:5px solid #158364}article.fail{border-color:#b83325}
#filter:checked~article.pass{display:none}a{display:inline-block;margin-right:20px}
span{display:block;overflow:hidden}img{display:block;image-rendering:pixelated}</style>
<main><h1>菜单文字 · Chrome 与 Rufluent</h1>"""]
    failures = sum(row["failed"] for row in rows)
    page.append(f"<p>{len(rows)} 段 · {failures} 个菜单项像素超限。局部图按原像素放大 4 倍，点击查看整帧。</p>")
    page.append('<input type="checkbox" id="filter" checked><label for="filter">只看像素超限项</label>')
    for row in rows:
        mode, state = row["mode"], row["state"]
        style = "fail" if row["failed"] else "pass"
        page.append(f'<article class="{style}"><b>{escape(mode)} · {escape(state)} · {escape(row["label"])}</b>')
        page.append(f'<p>图层 {row["layer"]} · LCD 禁用原因 {escape(row["lcd"])} · '
                    f'超 8 像素数　文字 {row["textOver8"]} / 菜单项 {row["over8"]}</p>')
        x, y, right, bottom = row["text"]
        for root, title, count in [(web, "Chrome", row["webChroma"]), (native, "Rufluent", row["nativeChroma"])]:
            file = root / f"{mode}-{state}.png"
            link = quote(Path(os.path.relpath(file, out)).as_posix())
            page.append(f'<a href="{link}">{title} · {count} 个非灰像素'
                        f'<span style="width:{4*(right-x)}px;height:{4*(bottom-y)}px">'
                        f'<img src="{link}" alt="{title}" width="{1600*int(mode[-1])}" '
                        f'style="margin:-{4*y}px 0 0 -{4*x}px"></span></a>')
        page.append("</article>")
    (out / "index.html").write_text("".join(page) + "</main></html>", encoding="utf8")


native, web = map(Path, sys.argv[1:])
report = read(native / "report.json")
assert set(report["cases"]) == {"light-1", "dark-1", "light-2", "dark-2"}
rows = [row for mode, case in report["cases"].items() for row in compare(mode, web, native, case)]
out = Path(tempfile.mkdtemp(prefix="menu-layers-", dir="target/rust"))
(out / "report.json").write_text(json.dumps(dict(rows=rows, issues=report["issues"]), indent=2), encoding="utf8")
review(rows, out, web, native)
print(out)
print(Counter((row["lcd"], row["webChroma"] > 0, row["failed"]) for row in rows))
sys.exit(int(bool(report["issues"]) or any(row["failed"] for row in rows)))
