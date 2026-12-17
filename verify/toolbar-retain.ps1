param([switch]$Replay)
$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
try {
    if(!$Replay){
        node reference/toolbar-retain.cjs
        if($LASTEXITCODE){throw 'React toolbar selection capture failed'}
    }
    node reference/toolbar-retain-input.cjs
    if($LASTEXITCODE){throw 'Slint toolbar selection replay failed'}
}finally{Pop-Location}
