"""Verify bilingual entry points and local Markdown links without rewriting sources."""
from pathlib import Path
import re
import subprocess
import tomllib

root = Path(__file__).resolve().parents[1]
files = subprocess.check_output(
    ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
    cwd=root,
).decode("utf-8").split("\0")
docs = {root / name for name in files if name.endswith(".md")}
package = tomllib.loads((root / "Cargo.toml").read_text(encoding="utf-8"))["package"]
for name in ("README.md", "README.zh-CN.md"):
    readme = (root / name).read_text(encoding="utf-8")
    assert f"]({package['repository']})" in readme, f"Repository link differs from Cargo.toml in {name}"
    dependency = f'{package["name"]} = "={package["version"]}"'
    if package["version"].endswith("-dev"):
        dependency = f'{package["name"]} = {{ path = "../Rufluent", version = "={package["version"]}" }}'
        assert 'rufluent = "=0.1.0-alpha.1"' in readme
    assert "RAL-1.0" in readme and "#Ruvue #Rufluent" in readme
    assert dependency in readme, f"Expected {dependency} in {name}"
pairs = 0
for path in sorted(docs):
    source = path.read_text(encoding="utf-8-sig")
    if path.name.endswith(".zh-CN.md"):
        default = path.with_name(path.name.removesuffix(".zh-CN.md") + ".md")
        assert default in docs, f"Missing English entry for {path}"
        assert f"]({default.name})" in source[:350], f"Missing English link in {path}"
        assert f"]({path.name})" in default.read_text(encoding="utf-8-sig")[:350], path
        pairs += 1
    else:
        title = source.splitlines()[0]
        assert re.search("[A-Za-z]", title) and not re.search("[\u4e00-\u9fff]", title), path
    for link in re.findall(r"\]\(([^)]+)\)",source):
        target, _, fragment = link.partition("#")
        if fragment and "://" not in target and (not target or target.endswith(".md")):
            page = path.parent / target if target else path
            headings = re.findall(r"^#{1,6} +(.+)$", page.read_text(encoding="utf-8"), re.M)
            anchors = {re.sub(r"[^\w -]", "", h.lower()).strip().replace(" ", "-") for h in headings}
            assert fragment in anchors, (path, link)
        if not target or "://" in target or target.startswith("mailto:"):
            continue
        assert (path.parent / target).exists(), (path, target)
        if target.endswith(".md"):
            assert (path.parent / target).resolve() in docs, (path, target)
print(f"{len(docs)} Markdown files checked, {pairs} bilingual pairs")
