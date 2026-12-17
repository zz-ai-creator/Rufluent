
. "$PSScriptRoot/../tools/utf8.ps1"
$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot
$viewer=if($env:SLINT_VIEWER){$env:SLINT_VIEWER}else{"$repo/.local/bin/slint-viewer.exe"}
Push-Location $repo
try{
    node reference/badge-tokens.cjs --check
    if($LASTEXITCODE){throw 'Badge tokens differ'}
    node reference/badges.cjs
    if($LASTEXITCODE){throw 'React badges failed'}
    node reference/badge-audit.cjs
    if($LASTEXITCODE){throw "Native badge values failed"}
    node reference/badge-slots.cjs
    if($LASTEXITCODE){throw 'Badge child layout or typography mismatch'}
    & "$PSScriptRoot/counter-precision.ps1"
    foreach($dark in 0,1){
        foreach($shape in 'circular','rounded','square'){
            foreach($away in 0,1){
                @{dark=[bool]$dark;shape=$shape;'away-mode'=[bool]$away}|ConvertTo-Json|Write-VmUtf8 .local/badges/state.json
                & $viewer --edition 1.19 --style fluent --backend winit-skia-software --load-data .local/badges/state.json --screenshot ".local/badges/native-$dark-$shape-$away.png" gallery/only-badges.slint
                if($LASTEXITCODE){throw 'Native badges failed'}
            }
        }
    }
    python reference/badge-compare.py
    if($LASTEXITCODE){throw 'Badge comparison failed'}
}finally{Pop-Location}
