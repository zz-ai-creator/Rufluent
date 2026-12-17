param([switch]$Replay)
$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
try {
    if(!$Replay){
        node reference/nav-scroll.cjs
        if($LASTEXITCODE){throw 'React drawer scroll capture failed'}
    }
    node reference/nav-scroll-input.cjs
    if($LASTEXITCODE){throw 'Slint drawer scroll replay failed'}
}finally{Pop-Location}
