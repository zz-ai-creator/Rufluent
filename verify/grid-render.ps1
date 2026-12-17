$ErrorActionPreference = 'Stop'
Push-Location (Split-Path $PSScriptRoot)
try {
    python -I tools/windows-lcd.py
    if ($LASTEXITCODE) { throw 'Renderer preparation failed' }
    cargo build --locked --features slint/accessibility,slint/unstable-winit-030 --bin grid-render --manifest-path verify/text-lcd/Cargo.toml --target-dir .local/text-cargo
    if ($LASTEXITCODE) { throw 'Virtual grid build failed' }
    python -I reference/grid-render.py
    if ($LASTEXITCODE) { throw 'Virtual grid performance comparison failed' }
    python -I reference/grid-render-uia.py
    if ($LASTEXITCODE) { throw 'Virtual grid selection accessibility failed' }
} finally { Pop-Location }
