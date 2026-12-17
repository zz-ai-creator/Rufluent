param([switch]$Replay)
$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
try {
    if(!$Replay){
        node reference/tag-deferred.cjs
        if($LASTEXITCODE){throw 'React deferred tag capture failed'}
    }
    node reference/tag-deferred-input.cjs
    if($LASTEXITCODE){throw 'Slint deferred tag replay failed'}
}finally{Pop-Location}
