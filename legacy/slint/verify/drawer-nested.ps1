param([switch]$Replay)
$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
try {
    if(!$Replay){
        node reference/drawer-nested.cjs
        if($LASTEXITCODE){throw 'React drawer nested capture failed'}
    }
    node reference/drawer-nested-input.cjs
    if($LASTEXITCODE){throw 'Drawer nested mismatch'}
} finally {Pop-Location}
