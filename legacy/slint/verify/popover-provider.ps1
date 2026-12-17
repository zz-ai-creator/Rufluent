param([switch]$Replay)
$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
try {
    if(!$Replay){
        node reference/popover-provider.cjs
        if($LASTEXITCODE){throw 'React popover context capture failed'}
    }
    node reference/popover-provider-input.cjs
    if($LASTEXITCODE){throw 'Popover provider mismatch'}
} finally {Pop-Location}
