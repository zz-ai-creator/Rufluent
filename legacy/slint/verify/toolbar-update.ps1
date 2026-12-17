param([switch]$Replay)
$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
try {
    if(!$Replay){
        node reference/toolbar-update.cjs
        if($LASTEXITCODE){throw 'React toolbar update capture failed'}
    }
    node reference/toolbar-update-input.cjs
    if($LASTEXITCODE){throw 'Slint toolbar update replay failed'}
}finally{Pop-Location}
