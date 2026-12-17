param([switch]$Replay)
$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
try {
    if(!$Replay){
        node reference/drawer-provider.cjs
        if($LASTEXITCODE){throw 'React drawer context capture failed'}
    }
    node reference/drawer-provider-input.cjs
    if($LASTEXITCODE){throw 'Drawer provider mismatch'}
} finally {Pop-Location}
