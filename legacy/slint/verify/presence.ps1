param([switch]$Replay)
$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
try {
    if(!$Replay){
        node reference/presence.cjs
        if($LASTEXITCODE){throw 'React presence group capture failed'}
    }
    node reference/presence-input.cjs
    if($LASTEXITCODE){throw 'Presence provider mismatch'}
} finally {Pop-Location}
