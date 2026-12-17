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
        node reference/tag-picker-panel.cjs
        if($LASTEXITCODE){throw 'Picker reference failed'}
    }
    $dir="$repo/.local/tag-picker-panel"
    node reference/tag-picker-panel-boxes.cjs
    if($LASTEXITCODE){throw "Geometry failed"}
    foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
        foreach($mode in '','keyboard-'){
            @{'keyboard-mode'=($mode -ne '');scheme=$case.scheme;rtl=$case.rtl;preview=$true;size=$case.size;'anchor-y'=$case.top;'long-list'=$case.long}|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
            & $viewer --edition 1.19 --style fluent --backend winit-skia-software --load-data "$dir/state.json" --screenshot "$dir/native-$mode$($case.id).png" gallery/only-tag-picker.slint
            if($LASTEXITCODE){throw 'Picker render failed'}
        }
    }
    python reference/tag-picker-panel.py
    if($LASTEXITCODE){throw 'Picker comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
