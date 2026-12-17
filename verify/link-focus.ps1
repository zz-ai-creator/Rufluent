$ErrorActionPreference = 'Stop'
Push-Location (Split-Path $PSScriptRoot)
try {
    python -I tools/windows-lcd.py
    if ($LASTEXITCODE) { throw 'Backend preparation failed' }
    cargo build --locked --manifest-path verify/text-lcd/Cargo.toml --target-dir .local/text-cargo --features link-focus --bin link-focus
    if ($LASTEXITCODE) { throw 'Link focus build failed' }
    node reference/link-focus.cjs --native
    if ($LASTEXITCODE) { throw 'Link focus comparison failed' }
} finally {
    Pop-Location
}
