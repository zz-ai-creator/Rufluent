$ErrorActionPreference = 'Stop'
Push-Location (Split-Path $PSScriptRoot)
try {
    python -I tools/windows-lcd.py
    if ($LASTEXITCODE) { throw 'Backend preparation failed' }
    cargo build --locked --manifest-path verify/text-lcd/Cargo.toml --target-dir .local/text-cargo --features picker-form --bin combo-form
    if ($LASTEXITCODE) { throw 'Combobox form build failed' }
    node reference/combo-form.cjs --native
    if ($LASTEXITCODE) { throw 'Combobox form comparison failed' }
} finally {
    Pop-Location
}
