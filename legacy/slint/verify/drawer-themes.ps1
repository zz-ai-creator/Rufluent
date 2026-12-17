param([switch]$Replay)
. "$PSScriptRoot/../tools/utf8.ps1"

$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot
$viewer=if($env:SLINT_VIEWER){$env:SLINT_VIEWER}else{"$repo/.local/bin/slint-viewer.exe"}
$old=$env:SLINT_SCALE_FACTOR
try {
    Push-Location $repo
    $env:SLINT_SCALE_FACTOR='1'
    if(!$Replay){
        node reference/drawer-themes.cjs
        if($LASTEXITCODE){throw 'Drawer reference failed'}
    }
    $dir="$repo/.local/drawer-themes"
    foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
        $state=@{scheme=$case.scheme;rtl=$case.rtl;'at-end'=$case.end}
        if($case.nav){
            $state.small=$case.small
            $entry='gallery/only-nav-drawer.slint'
        }else{
            $state.bottom=$case.position -eq 'bottom'
            $state.overlay=$case.overlay
            $state.reduced=$true
            $entry='gallery/only-drawer.slint'
        }
        $state|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
        & $viewer --edition 1.19 --style fluent --backend winit-skia-software --load-data "$dir/state.json" --screenshot "$dir/native-$($case.id).png" $entry
        if($LASTEXITCODE){throw 'Drawer render failed'}
    }
    node reference/drawer-theme-input.cjs
    if($LASTEXITCODE){throw 'Drawer click replay failed'}
    python reference/drawer-themes.py
    if($LASTEXITCODE){throw 'Drawer comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
