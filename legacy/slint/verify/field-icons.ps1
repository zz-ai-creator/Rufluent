$ErrorActionPreference = 'Stop'
Push-Location (Split-Path $PSScriptRoot)
try {
    node reference/field-grid.cjs
    if ($LASTEXITCODE) { throw 'Field grid mismatch' }
    node reference/field-icons.cjs
    if ($LASTEXITCODE) { throw 'Field icon layout mismatch' }
    node reference/field-icon-pixels.cjs
    if ($LASTEXITCODE) { throw 'Field icon reference failed' }
    python -I tools/windows-lcd.py
    if ($LASTEXITCODE) { throw 'Renderer preparation failed' }
    cargo build --locked --features slint/accessibility,slint/unstable-winit-030 --bin field-icon-dpi --manifest-path verify/text-lcd/Cargo.toml --target-dir .local/text-cargo
    if ($LASTEXITCODE) { throw 'Field icon build failed' }
    python -I reference/field-icon-pixels.py
    if ($LASTEXITCODE) { throw 'Field icon pixels mismatch' }
} finally { Pop-Location }
