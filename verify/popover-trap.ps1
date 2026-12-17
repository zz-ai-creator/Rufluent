param([switch]$Replay)
$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
try {
    if(!$Replay){
        node reference/popover-trap.cjs
        if($LASTEXITCODE){throw 'React popover trap capture failed'}
    }
    node reference/popover-trap-input.cjs
    if($LASTEXITCODE){throw 'Popover trap mismatch'}
} finally {Pop-Location}
