$ErrorActionPreference = 'Stop'
Push-Location (Split-Path $PSScriptRoot)
try {
    python -I tools/windows-lcd.py
    if ($LASTEXITCODE) { throw 'Backend preparation failed' }
    cargo build --locked --manifest-path verify/text-lcd/Cargo.toml --target-dir .local/text-cargo --features link-focus --bin button-activation
    if ($LASTEXITCODE) { throw 'Button activation build failed' }
    node reference/link-focus.cjs --native --buttons
    if ($LASTEXITCODE) { throw 'Button activation comparison failed' }
} finally {
    Pop-Location
}
