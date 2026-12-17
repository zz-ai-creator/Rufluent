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
        node reference/dialog-fit.cjs --themes
        if($LASTEXITCODE){throw 'Dialog reference failed'}
    }
    $dir="$repo/.local/dialog-fit-themes"
    foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
        @{scheme=$case.scheme;rtl=$case.rtl;opened=$true;'reduced-motion'=$true;start=$case.start;mode=if($case.mode -eq 'modal'){0}else{2};'frame-width'=$case.width;'frame-height'=$case.height}|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
        & $viewer --edition 1.19 --style fluent --backend winit-skia-software --load-data "$dir/state.json" --screenshot "$dir/native-$($case.id).png" "gallery/only-dialog-fit.slint"
        if($LASTEXITCODE){throw 'Dialog render failed'}
    }
    python reference/dialog-fit-themes.py
    if($LASTEXITCODE){throw 'Dialog comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
