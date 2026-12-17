param([switch]$Replay)
$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
try{
    node tools/provider.cjs gallery/only-menu-provider.slint.in --check
    if($LASTEXITCODE){throw 'Stale menu provider template'}
    if($Replay){node reference/menu-pages.cjs --native}else{node reference/menu-pages.cjs}
    if($LASTEXITCODE){throw 'Menu provider selection mismatch'}
}finally{Pop-Location}
