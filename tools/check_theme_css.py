"""Check package style imports and preset inheritance in an isolated consumer."""
import argparse
import json
from pathlib import Path
import subprocess
from PIL import Image

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("cli", type=Path)
parser.add_argument("--engine", choices=["quickjs","v8"], required=True)
parser.add_argument("--ruvis-path", type=Path, required=True)
args = parser.parse_args()
out = Path("target/theme-css").resolve()
out.mkdir(parents=True, exist_ok=True)
(out / "src").mkdir(exist_ok=True)
(out / "src/lib.rs").touch()
manifest = out / "Cargo.toml"
manifest.write_bytes(b"""[workspace]
[package]
name = "theme-consumer"
version = "0.1.0"
edition = "2024"
[dependencies]
kit = { package = "rufluent", path = "../../crates/rufluent" }
[package.metadata.ruvue]
entry = "App.ruvue"
""")
themes = json.loads(Path("catalog/themes.json").read_bytes())["themes"]
app = ['<script setup>', 'const strong = ref(false)', 'function change() { strong.value = !strong.value }',
       '</script>', '<template>', '  <window width="400px" height="320px">']
steps = []
for name, values in themes.items():
    app.append(f'    <div class="{name}"><div class="body1 sample">{name}</div></div>')
    steps.append({"assertStyle": dict(label=name, color=values["colorNeutralForeground1"],
                                     fontSize=14, fontWeight=400)})
app.append('    <div class="body1" :class="{ emphasis: strong }" aria-label="Change" @click="change"><text>Weight</text></div>')
steps.extend([{"click":"Change"}, {"assertStyle":{"label":"Weight","fontWeight":600}},
              {"click":"Change"}, {"assertStyle":{"label":"Weight","fontWeight":400}}])
app += ["  </window>", "</template>", "<style scoped>"]
app += [f'@import "kit/{name}.css";' for name in [*themes, "typography"]]
app += [".emphasis { --fontWeightRegular: 600; }", ".sample { color: var(--colorNeutralForeground1); background: var(--colorNeutralBackground1); }",
        "</style>", ""]
(out / "App.ruvue").write_bytes("\n".join(app).encode())
scenario = out / "test.json"

for theme in ("light", "dark"):
    for scale in (1, 2):
        screenshot = out / f"{args.engine}-{theme}-{scale}.png"
        scenario.write_bytes(json.dumps([*steps, {"screenshot": screenshot.as_posix()}]).encode())
        result = subprocess.run([args.cli, "test", "--manifest-path", manifest, "--engine", args.engine,
                                 "--scenario", scenario, "--ruvis-path", args.ruvis_path,
                                 "--theme", theme, "--scale", str(scale), "--json"],
                                capture_output=True, timeout=240)
        (out / f"{args.engine}-{theme}-{scale}.json").write_bytes(result.stdout)
        data = json.loads(result.stdout)
        if (result.returncode or not data["ok"] or data["diagnostics"] or data["engine"] != args.engine
                or len(data["steps"]) != len(steps) + 1
                or not all(s["ok"] for s in data["steps"])):
            raise RuntimeError((args.engine, theme, scale, data.get("engine"), data["diagnostics"][:3]))
        with Image.open(screenshot) as image:
            if image.size != (400 * scale, 320 * scale):
                raise ValueError(image.size)
        print(args.engine, theme, scale, len(themes), "theme imports and inherited Body1 styles passed")
