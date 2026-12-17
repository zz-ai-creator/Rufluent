param([switch]$Replay)
$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
try {
    node tools/provider.cjs gallery/only-positioning.slint.in --check
    if($LASTEXITCODE){throw 'Stale positioning gallery'}
    if(!$Replay){
        node reference/positioning.cjs
        if($LASTEXITCODE){throw 'React drawer context capture failed'}
    }
    node reference/positioning-input.cjs
    if($LASTEXITCODE){throw 'Positioning provider mismatch'}
} finally {Pop-Location}
