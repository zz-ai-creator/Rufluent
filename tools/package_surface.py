"""Verify Cargo file coverage and exercise named imports from an isolated consumer."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile


def run(*command, success=True):
    result = subprocess.run(command, capture_output=True, encoding="utf-8", timeout=120)
    if (result.returncode == 0) != success:
        raise RuntimeError(result.stdout[-800:] + result.stderr[-800:])
    return result.stdout


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cli",type=Path)
    args = parser.parse_args()
    os.environ["CARGO_NET_OFFLINE"]="true"
    package = Path("crates/rufluent").resolve()
    files = {Path(line).as_posix() for line in run("cargo","package","--allow-dirty","--list","-p","rufluent").splitlines()}
    index = package/"src/index.ts"
    exports = {}
    for line in index.read_text().splitlines():
        name,path = re.fullmatch(r'export \{ default as (\w+) \} from "([^"]+)"',line).groups()
        source=(index.parent/path).resolve(strict=True).relative_to(package).as_posix()
        if name in exports or source not in files:
            raise ValueError(line)
        exports[name]=source
    for name in ("RImage","RAvatar","RTheme","RButton","RText","RInput","RTabList","RPresenceBadge"):
        assert name in exports
    assert {"src/index.ts","icons/LICENSE.txt","components/RFieldSurface.ruvue"}<=files
    notices = ["LICENSE", *(f"licenses/{name}.txt" for name in
                  ("microsoft-fluentui","react-components","react-badge","react-avatar","react-theme","react-image","tokens"))]
    for notice in notices:
        assert notice in files and (package/notice).read_bytes()==Path(notice).read_bytes(), notice
    for path in Path("apps/gallery").rglob("*.ruvue"):
        for spec in re.findall(r"""from\s+['"]([^'"]+)['"]""",path.read_text(encoding="utf8")):
            if spec!="rufluent" and not (path.parent/spec).resolve(strict=True).is_relative_to(Path("apps/gallery/src").resolve()):
                raise ValueError("Non-public Gallery dependency: "+spec)
    root=Path("target/package-probes")
    root.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        app=Path(tmp)
        (app/"src").mkdir()
        (app/"src/lib.rs").write_text("use kit as _;\n")
        manifest=app/"Cargo.toml"
        manifest.write_text(f"""[workspace]
[package]
name = "sample-reader"
version = "0.1.0"
edition = "2024"
[dependencies]
kit = {{ package = "rufluent", path = "{package.as_posix()}" }}
[package.metadata.ruvue]
entry = "src/App.ruvue"
""",encoding="utf8")
        view=app/"src/App.ruvue"
        for name in ("RButton","RFieldSurface","Button"):
            view.write_text(f"""<script setup lang="ts">
import {{ RText, {name} as Action }} from "kit"
</script>
<template><window width="240px" height="80px"><RText>Example</RText><Action label="Test"/></window></template>
""")
            public=name=="RButton"
            data=json.loads(run(str(args.cli),"check","--manifest-path",str(manifest),"--json",success=public))
            assert data["ok"]==public
            if not public:
                assert name in str(data["diagnostics"]),data["diagnostics"]
    print(len(exports),"named exports. Renamed import accepted. Private dependency rejected.")


if __name__=="__main__":
    main()
