param([switch]$Replay)
$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
try {
    python -I tools/windows-lcd.py
    if($LASTEXITCODE){throw 'Renderer preparation failed'}
    if(!$Replay){
        node reference/button-border.cjs
        if($LASTEXITCODE){throw 'React border capture failed'}
    }
    cargo run --locked --manifest-path verify/text-lcd/Cargo.toml --target-dir .local/text-cargo --features button-border --bin button-border
    if($LASTEXITCODE){throw 'Border comparison failed'}
} finally {Pop-Location}
