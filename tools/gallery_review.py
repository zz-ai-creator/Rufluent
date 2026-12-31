"""Run all three local Gallery comparisons without building a host or copying any PNGs."""
import argparse
from html import escape
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from gallery_controls import validate_inventory

if not __debug__:
    raise RuntimeError("Enable assertions")

parser = argparse.ArgumentParser(description=__doc__)
for arg in ("gallery", "controls", "groups", "panels"):
    parser.add_argument(arg, type=Path)
args = parser.parse_args()
out = Path(tempfile.mkdtemp(dir="target/rust", prefix="gallery-review-")).resolve()
print(out, flush=True)
keys = ("light-1", "light-2", "dark-1", "dark-2")
inventory = json.loads((args.gallery/"report.json").read_bytes())
views = sorted(inventory[keys[0]])
assert len(views)==57 and all(sorted(inventory[key])==views for key in keys)
sections = []
reports = {}
pair_groups = {}
seen = set()
for suite, option, count in (("controls","--actions",380),("groups","--groups",60),("panels","--panels",44)):
    run = subprocess.run([sys.executable, "-B", Path(__file__).with_name("gallery_controls.py"),
                          args.gallery, getattr(args,suite), option], stdout=subprocess.PIPE)
    if run.returncode not in (0,1):
        raise SystemExit(run.returncode)
    folder = Path(run.stdout.decode().splitlines()[0]).resolve()
    assert folder.parent==out.parent
    rows = json.loads((folder/"report.json").read_bytes())
    assert len(rows)==count and not set(rows).intersection(seen)
    assert run.returncode==int(any(v["issues"] for v in rows.values()))
    seen.update(rows)
    for key, row in rows.items():
        mode, view, cell = key.split("/")
        assert mode in keys and view in views and view==row["view"] and cell==row["cell"]
        reports[key] = dict(row, suite=suite)
    # Reuse the existing lazy-loading crops. Every report lives one level below target/rust.
    articles = (folder/"index.html").read_text("utf8").split("<article ")[1:]
    assert len(articles)==count
    labels = [text.split("<h2>",1)[1].split(" · ",1)[0] for text in articles]
    validate_inventory(suite, rows, labels)
    pairs = json.loads((folder / "failed-pairs.json").read_bytes())
    assert pairs.keys() == {key for key, row in rows.items() if row["issues"]}
    for label, pair in pairs.items():
        pair_groups.setdefault(pair, []).append(label)
    for label, text in zip(labels, articles, strict=True):
        mode, view, cell = label.split("/")
        sections.append((view, mode, cell, '<article data-view="'+escape(view)+'" data-mode="'+mode+'" '+
                         text.split("</article>",1)[0]+"</article>"))

failed = [k for k,r in reports.items() if r["issues"]]
# Diagnostic only. Keep every original view, state and score in report.json.
assert sorted(label for group in pair_groups.values() for label in group) == sorted(failed)
(out / "failed-pairs.json").write_text(json.dumps(pair_groups, indent=2), encoding="utf8")
assert all({r["view"] for k,r in reports.items() if k.startswith(mode+"/")}==set(views) for mode in keys)
summary = {"regions":len(reports), "passed":len(reports)-len(failed), "covered":len(views),
           "passingViews":len(views)-len({reports[k]["view"] for k in failed}), "failed":failed}
(out/"report.json").write_text(json.dumps({"summary":summary,"regions":reports},indent=2),encoding="utf8")
print(json.dumps(summary), flush=True)

head = """<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>Rufluent · Gallery 局部对照</title>
<style>
body{margin:0;background:#edf2f6;color:#15283e;font:15px system-ui}
header{padding:14px 4%;background:#142e48;color:white;position:sticky;top:0;z-index:2}
h1{font-size:20px;margin:0 0 6px}select,label{font:inherit;margin:4px 12px 4px 0}
article{padding:12px 20px;margin:14px 4%;background:white;border-radius:8px;overflow:auto;border-left:5px solid #20785a}
h2{font-size:16px;margin:0 0 5px}.failed{border-color:#ba3a22}
figure{margin:6px 0}figcaption{padding:4px 0;color:#46617c}figure div{overflow:hidden;position:relative}img{position:absolute}
</style><header><h1>Rufluent · Gallery 局部对照</h1>"""
def menu(name, options, title):
    return ('<select id="'+name+'" aria-label="'+title+'"><option value="">'+title+'</option>'+
            ''.join('<option>'+escape(o)+'</option>' for o in options)+'</select>')

head += (f'视图覆盖 {len(views)}/57 · 所检区域都通过的视图 {summary["passingViews"]}/57 · '
         f'区域通过 {summary["passed"]}/{len(reports)} · 点击局部查看原图<br>'+
         menu("view",views,"所有视图")+menu("mode",keys,"主题与倍率")+
         '<label><input type="checkbox" id="only">只看超限</label><output></output></header>')
tail = """<script>
const get=id=>document.getElementById(id)
function filter(){
  let count=0, failed=0
  for(const row of document.querySelectorAll('article')){
    const bad=row.classList.contains('failed')
    row.hidden=['view','mode'].some(k=>get(k).value && row.dataset[k]!==get(k).value)||(get('only').checked&&!bad)
    if(!row.hidden){count++;if(bad)failed++}
  }
  document.querySelector('output').textContent=count+' 个区域 · '+failed+' 个超限'
}
document.addEventListener('change',filter)
filter()
</script></html>"""
(out/"index.html").write_text(head+'\n'.join(s[-1] for s in sorted(sections))+tail,encoding="utf8")
raise SystemExit(int(bool(failed)))
