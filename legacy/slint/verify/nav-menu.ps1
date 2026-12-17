param([switch]$Replay)
$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
try{
    if(!$Replay){
        node reference/nav-menu.cjs
        if($LASTEXITCODE){throw 'React keys failed'}
    }
    foreach($id in 0..3){
        node reference/nav-menu-input.cjs $id
        if($LASTEXITCODE){throw "Nav replay failed $id"}
    }
}finally{Pop-Location}
