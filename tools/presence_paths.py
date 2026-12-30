"""Compare the Rust badge selection functions with actual React SVG paths."""
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

class CustomIcon(HTMLParser):
    """Read the literal #icon slot from the consumer fixture."""

    def __init__(self):
        super().__init__()
        self.inside = False
        self.fields = []

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if tag == "rpresencebadge":
            self.label = attrs.get("aria-label")
        if tag == "template" and "#icon" in attrs:
            self.inside = True
            self.fields.append(self.label)
        if self.inside and tag == "svg":
            self.fields.append(attrs["viewbox"])
        if self.inside and tag == "path":
            self.fields.append(attrs["d"])

    def handle_endtag(self, tag):
        if tag == "template":
            self.inside = False


custom = CustomIcon()
custom.feed(Path("examples/presence/src/App.rv").read_text(encoding="utf-8"))
custom.close()
kit = Path("crates/rufluent/src")
reference = Path(sys.argv[1])
script = (kit / "RPresenceBadge.rv").read_text(encoding="utf-8")
logic = script.split('<script lang="rust">', 1)[1].split("</script>", 1)[0]
probe = """
mod icons {
    include!(PATH_SOURCE);
}
use icons::path as presence_path;
""".replace("PATH_SOURCE", json.dumps((kit / "presence_icons.rs").resolve().as_posix()))
probe += logic + """
fn emit(p: Props) {
    println!("{}|{}|{}", identity(&p), bounds(&p), path(&p));
}
fn main() {
    for office in [false, true] {
        for size in ["tiny","extra-small","small","medium","large","extra-large"] {
            for status in ["available","away","blocked","busy","do-not-disturb",
                           "offline","out-of-office","unknown"] {
                let p = Props { status: Some(status.into()), size: Some(size.into()),
                                out_of_office: Some(office), aria_label: None };
                emit(p);
            }
        }
    }
    emit(Props { status: None, size: None, out_of_office: None, aria_label: None });
    for away in [false, true] {
        emit(Props {
            status: Some(if away { "away" } else { "available" }.into()),
            size: Some(if away { "extra-large" } else { "small" }.into()),
            out_of_office: Some(away), aria_label: Some("Morgan".into()),
        });
    }
}
"""
with tempfile.TemporaryDirectory(dir="target/rust") as tmp:
    directory = Path(tmp).resolve()
    source = directory / "paths.rs"
    binary = directory / ("paths.exe" if os.name == "nt" else "paths")
    source.write_text(probe, encoding="utf-8")
    subprocess.run(["rustc", "--edition=2021", "-Adead_code", source, "-o", binary], check=True)
    result = subprocess.check_output([binary], text=True).splitlines()

for key in ("light-1", "light-2", "dark-1", "dark-2"):
    states = json.loads((reference / f"{key}.json").read_bytes())["states"]
    for phase in ("rest", "away", "back"):
        rows = states[phase]["rows"]
        if len(rows) != 99 or len(result) != 99:
            raise ValueError("Unexpected presence matrix size")
        selected = result[:97] + [result[98 if phase == "away" else 97]]
        selected.append("|".join(custom.fields))
        for i, (row, actual) in enumerate(zip(rows, selected, strict=True)):
            if actual.split("|") != [row["name"], row["viewBox"], *row["paths"]]:
                raise ValueError((key, phase, i, row["name"]))
    print(key, len(selected), "badge paths and names matched across all three states")
