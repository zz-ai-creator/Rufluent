$ErrorActionPreference = 'Stop'
Push-Location (Split-Path $PSScriptRoot)
try {
    python -I tools/windows-lcd.py
    if ($LASTEXITCODE) { throw 'Backend preparation failed' }
    cargo build --locked --manifest-path verify/text-lcd/Cargo.toml --target-dir .local/text-cargo --features picker-form --bin tag-picker-form
    if ($LASTEXITCODE) { throw 'TagPicker form build failed' }
    node reference/tag-picker-form.cjs --native
    if ($LASTEXITCODE) { throw 'TagPicker form comparison failed' }
} finally {
    Pop-Location
}
