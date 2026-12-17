param([switch]$Replay)
$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
try {
    if(!$Replay){
        node reference/list-replace.cjs
        if($LASTEXITCODE){throw 'React list capture failed'}
    }
    node reference/list-replace-input.cjs
    if($LASTEXITCODE){throw 'Slint list replay failed'}
}finally{Pop-Location}
