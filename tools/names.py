"""Assert accessible names independently of visible button captions."""
import json
from pathlib import Path
import subprocess
import sys

from evidence import digest

cli, ruvis = sys.argv[1:]
entry = Path("examples/probes/Names.ruvue")
components = Path("crates/rufluent/components")
sources = [entry, components/"RButton.ruvue", components/"RTheme.ruvue", Path("tools/names.py")]
result = subprocess.run([cli,"tree",str(entry),"--backend","ruvis","--ruvis-path",ruvis,"--json"],
                        capture_output=True,encoding="utf8",timeout=150)
tree = json.loads(result.stdout)
if result.returncode or not tree["ok"]:
    raise RuntimeError(tree["diagnostics"])
labels = [node["label"] for node in tree["elements"] if node["role"]=="Button"]
report = dict(sources={p.as_posix():digest(p) for p in sources},
              cliSha256=digest(Path(cli)),labels=labels)
Path("catalog/button-names.json").write_text(json.dumps(report,indent=2)+"\n",newline="\n")
if labels != ["Save","Send"]:
    raise SystemExit(f"Unexpected button names {labels!r}")
print("Verified default and explicit accessible names.")
