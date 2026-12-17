param([switch]$Replay)
$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
try {
    if(!$Replay){
        node reference/tab-replace.cjs
        if($LASTEXITCODE){throw 'React tab capture failed'}
    }
    node reference/tab-replace-input.cjs
    if($LASTEXITCODE){throw 'Slint tab replay failed'}
}finally{Pop-Location}
