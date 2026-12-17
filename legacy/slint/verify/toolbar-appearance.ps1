param([switch]$Replay)
$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
try {
    if(!$Replay){
        node reference/toolbar-appearance.cjs
        if($LASTEXITCODE){throw 'React toolbar appearance capture failed'}
    }
    node reference/toolbar-appearance-input.cjs
    if($LASTEXITCODE){throw 'Slint toolbar appearance replay failed'}
}finally{Pop-Location}
