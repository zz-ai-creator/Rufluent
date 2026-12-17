param([switch]$Replay)
$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
try {
    if(!$Replay){
        node reference/grid.cjs --traversal
        if($LASTEXITCODE){throw 'Grid reference capture failed'}
    }
    python -I tools/windows-lcd.py
    if($LASTEXITCODE){throw 'Renderer preparation failed'}
    cargo build --locked --manifest-path verify/text-lcd/Cargo.toml --target-dir .local/text-cargo --features grid-traversal --bin grid-traversal
    if($LASTEXITCODE){throw 'Grid traversal build failed'}
    node reference/grid-traversal.cjs --native
    if($LASTEXITCODE){throw 'Grid traversal mismatch'}
} finally {Pop-Location}
