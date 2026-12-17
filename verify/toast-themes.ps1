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
        node reference/toast.cjs --themes
        if($LASTEXITCODE){throw 'Toast reference failed'}
    }
    $dir="$repo/.local/toast-themes"
    foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
        $case|Select-Object scheme,rtl,inverted|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
        & $viewer --edition 1.19 --style fluent --backend winit-skia-software --load-data "$dir/state.json" --screenshot "$dir/native-$($case.id).png" "gallery/only-toast.slint"
        if($LASTEXITCODE){throw 'Toast render failed'}
    }
    node reference/toast-input.cjs
    if($LASTEXITCODE){throw 'Toast input mismatch'}
    python reference/toast-themes.py
    if($LASTEXITCODE){throw 'Toast comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
