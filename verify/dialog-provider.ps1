param([switch]$Replay)
$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
try {
    if(!$Replay){
        node reference/dialog-v9.cjs
        if($LASTEXITCODE){throw 'Dialog base reference failed'}
        node reference/dialog-provider.cjs
        if($LASTEXITCODE){throw 'React dialog context capture failed'}
    }
    node reference/dialog-provider-input.cjs
    if($LASTEXITCODE){throw 'Dialog provider mismatch'}
} finally {Pop-Location}
