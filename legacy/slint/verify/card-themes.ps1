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
        node reference/card-themes.cjs
        if($LASTEXITCODE){throw 'Card reference failed'}
    }
    $dir="$repo/.local/card-themes"
    foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
        $case|Select-Object scheme,rtl|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
        & $viewer --edition 1.19 --style fluent --backend winit-skia-software --load-data "$dir/state.json" --screenshot "$dir/native-$($case.id).png" "gallery/only-card.slint"
        if($LASTEXITCODE){throw 'Card render failed'}
    }
    python reference/card-themes.py
    if($LASTEXITCODE){throw 'Card comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
