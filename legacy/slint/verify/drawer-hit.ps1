param([switch]$Replay)
$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
try {
    if(!$Replay){
        node reference/drawer-hit.cjs
        if($LASTEXITCODE){throw 'React drawer hit capture failed'}
    }
    node reference/drawer-hit-input.cjs
    if($LASTEXITCODE){throw 'Drawer hit mismatch'}
} finally {Pop-Location}
