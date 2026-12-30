"""Audit tab traversal, including the portal boundary where Chrome leaves the document."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

if not __debug__:
    raise RuntimeError("Assertions required")
cli, renderer, reference = map(Path, sys.argv[1:])
out = Path(tempfile.mkdtemp(dir="target/rust",prefix="popover-navigation-")).resolve()
print(out,flush=True)
cases = json.loads((reference/"navigation.json").read_bytes())
assert len(cases)==3
issues = []
for i,case in enumerate(cases):
    actions,probes = [],[]
    keys,trace = case["keys"],case["trace"]
    assert len(keys)==len(trace) and keys[:2]==["Tab","Enter"]
    for key,(focus,opened) in zip(keys,trace):
        actions.extend([{"key":key},{"advanceMs":500}])
        actions.append({"assertVisible" if opened else "assertHidden":"Review"})
        labels = ["Details","Status","Options","After"]
        if opened:
            labels += ["Review","Keep"]
        if focus is None:
            actions.append({'assertFocused':None})
        probes.append((len(actions),labels,focus))
        actions.extend({"inspect":label} for label in labels)
    scenario = out/f"case-{i}.json"
    scenario.write_text(json.dumps(actions))
    p = subprocess.run([cli,"test","-p","rufluent-popovers","--scenario",scenario,"--engine","native",
                        "--ruvis-path",renderer,"--motion","reduce","--json"],capture_output=True)
    (out/f"case-{i}.trace.json").write_bytes(p.stdout)
    data = json.loads(p.stdout)
    assert not p.returncode and data["ok"] and not data["requiresVm"], str(data["diagnostics"])[:300]
    for j,(start,labels,focus) in enumerate(probes):
        active = [label for k,label in enumerate(labels) if data["steps"][start+k]["semantics"]["focused"]]
        if active != ([] if focus is None else [focus]):
            issues.append({"case":i,"keys":keys[:j+1],"expected":focus,"actual":active})
print(issues)
(out/"issues.json").write_text(json.dumps(issues,indent=2))
sys.exit(int(bool(issues)))
