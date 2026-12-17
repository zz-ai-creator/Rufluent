param([switch]$Replay)
$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
try{
    if(!$Replay){
        node reference/nav-drawer-split.cjs
        if($LASTEXITCODE){throw 'React keys failed'}
    }
    foreach($id in 0..19){
        node reference/nav-drawer-keys-input.cjs $id split
        if($LASTEXITCODE){throw "Nav replay failed $id"}
    }
}finally{Pop-Location}
