$ErrorActionPreference = 'Stop'
Push-Location (Split-Path $PSScriptRoot)
try {
    python -I tools/windows-lcd.py
    if ($LASTEXITCODE) { throw 'Backend preparation failed' }
    cargo build --locked --manifest-path verify/text-lcd/Cargo.toml --target-dir .local/text-cargo --features menu-traversal --bin menu-traversal
    if ($LASTEXITCODE) { throw 'Menu traversal build failed' }
    python -I reference/menu-traversal.py
    if ($LASTEXITCODE) { throw 'Menu traversal comparison failed' }
} finally {
    Pop-Location
}
