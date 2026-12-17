param([switch]$Reset)
. "$PSScriptRoot/../tools/utf8.ps1"

$ErrorActionPreference='Stop'
Set-Location "$PSScriptRoot/.."
$viewer=(Get-ChildItem .local/bin -Filter slint-viewer.exe -Recurse | Select-Object -First 1).FullName
$dir='.local/probe'
if ($Reset -or !(Test-Path "$dir/main.slint")) {
New-Item -ItemType Directory -Force "$dir/src" | Out-Null
@"
export global Tokens { out property <color> accent: #215ac4; }
"@ | Write-VmUtf8 "$dir/theme.slint"
@"
import { Tokens } from "theme.slint";
export component Tile inherits Rectangle {
    background: Tokens.accent;
    in property <string> label;
    callback activate();
    Text { text: root.label; color: white; horizontal-alignment: center; vertical-alignment: center; }
    TouchArea { clicked => { root.activate(); } }
}
"@ | Write-VmUtf8 "$dir/tile.slint"
@"
import { Tile } from "tile.slint";
export component Probe inherits Window {
    background: #c44121; width: 320px; height: 160px; title: "Rufluent Probe";
    in-out property <string> caption: "Apply";
    property <bool> done: false;
    callback accepted();
    Tile { x: 0px; width: 320px; height: 160px; label: root.done ? "OK" : root.caption;
        activate => { root.done = !root.done; root.accepted(); }
    }
}
"@ | Write-VmUtf8 "$dir/main.slint"
'{"caption":"Apply"}' | Write-VmUtf8 "$dir/data.json"
@"
[workspace]
resolver = "2"

[package]
name="vm-probe"
version="0.1.0"
edition="2021"
[dependencies]
slint={version="=1.19.1",default-features=false,features=["std","backend-winit","renderer-skia-software","compat-1-2"]}
[profile.dev]
incremental=true
debug="line-tables-only"
"@ | Write-VmUtf8 "$dir/Cargo.toml"
@"
slint::slint! { export { Probe } from "../main.slint"; }
fn main() -> Result<(), slint::PlatformError> {
    slint::BackendSelector::new().backend_name("winit".into()).renderer_name("skia-software".into()).select()?;
    let ui = Probe::new()?;
    ui.set_caption("Apply".into());
    ui.on_accepted(|| println!("accepted"));
    ui.run()
}
"@ | Write-VmUtf8 "$dir/src/main.rs"
}
