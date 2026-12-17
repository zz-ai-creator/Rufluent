$ErrorActionPreference = 'Stop'
Push-Location (Split-Path $PSScriptRoot)
try {
    python -I tools/windows-lcd.py
    if ($LASTEXITCODE) { throw 'Backend preparation failed' }
    cargo build --locked --manifest-path verify/text-lcd/Cargo.toml --target-dir .local/text-cargo --features listbox-focus --bin listbox-focus
    if ($LASTEXITCODE) { throw 'Listbox focus build failed' }
    node reference/listbox-focus.cjs --native
    if ($LASTEXITCODE) { throw 'Listbox focus comparison failed' }
} finally {
    Pop-Location
}
