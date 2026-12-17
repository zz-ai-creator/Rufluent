param([switch]$Replay)
$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
try{
    node tools/provider.cjs gallery/only-nav-provider.slint.in --check
    if($LASTEXITCODE){throw 'Stale Nav template'}
    if(!$Replay){
        node reference/nav-keys.cjs
        if($LASTEXITCODE){throw 'React keys failed'}
    }
    foreach($id in 0..7){
        node reference/nav-keys-input.cjs $id
        if($LASTEXITCODE){throw "Nav replay failed $id"}
        if($id -lt 4){
            node reference/nav-keys-input.cjs $id provider
            if($LASTEXITCODE){throw "Provider replay failed $id"}
        }
    }
}finally{Pop-Location}
