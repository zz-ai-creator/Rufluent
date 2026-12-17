$ErrorActionPreference = 'Stop'
Push-Location (Split-Path $PSScriptRoot)
try {
    New-Item -ItemType Directory -Force -Path .local | Out-Null
    rustc --edition 2021 --test host/table_selection.rs -o .local/grid-selection-tests.exe
    if ($LASTEXITCODE) { throw 'Selection index test build failed' }
    & .local/grid-selection-tests.exe
    if ($LASTEXITCODE) { throw 'Selection index mismatch' }
    python -I tools/windows-lcd.py
    if ($LASTEXITCODE) { throw 'Renderer preparation failed' }
    cargo build --locked --features slint/accessibility,slint/unstable-winit-030 --bin grid-selection --bin grid-pointer --manifest-path verify/text-lcd/Cargo.toml --target-dir .local/text-cargo
    if ($LASTEXITCODE) { throw 'Selection probe build failed' }
    node reference/grid-selection.cjs
    if ($LASTEXITCODE) { throw 'Grid selection mismatch' }
    node reference/grid-pointer.cjs
    if ($LASTEXITCODE) { throw 'Grid selection input mismatch' }
    node reference/grid-pointer.cjs --scroll
    if ($LASTEXITCODE) { throw 'Virtual grid selection mismatch' }
} finally { Pop-Location }
