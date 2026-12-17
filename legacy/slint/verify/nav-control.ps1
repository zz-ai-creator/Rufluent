param([switch]$Replay)
$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
try {
    if(!$Replay){
        node reference/nav-control.cjs
        if($LASTEXITCODE){throw 'React drawer control capture failed'}
    }
    node reference/nav-control-input.cjs
    if($LASTEXITCODE){throw 'Slint drawer control replay failed'}
}finally{Pop-Location}
