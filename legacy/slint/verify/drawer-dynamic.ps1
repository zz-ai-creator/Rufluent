param([switch]$Replay)
$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
try {
    if(!$Replay){
        node reference/drawer-dynamic.cjs
        if($LASTEXITCODE){throw 'React drawer dynamic capture failed'}
    }
    node reference/drawer-dynamic-input.cjs
    if($LASTEXITCODE){throw 'Drawer dynamic mismatch'}
} finally {Pop-Location}
