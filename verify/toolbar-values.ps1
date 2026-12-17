param([switch]$Replay)
$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
try {
    if(!$Replay){
        node reference/toolbar-values.cjs
        if($LASTEXITCODE){throw 'React toolbar selection capture failed'}
    }
    node reference/toolbar-values-input.cjs
    if($LASTEXITCODE){throw 'Slint toolbar selection replay failed'}
}finally{Pop-Location}
