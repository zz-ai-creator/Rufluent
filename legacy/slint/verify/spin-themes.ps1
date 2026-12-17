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
        node reference/spin.cjs --themes
        if($LASTEXITCODE){throw 'SpinButton reference failed'}
    }
    $dir="$repo/.local/spin-themes"
    foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
        $case|Select-Object scheme,rtl|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
        & $viewer --edition 1.19 --style fluent --backend winit-skia-software --load-data "$dir/state.json" --screenshot "$dir/native-$($case.id)-base.png" "gallery/only-spin.slint"
        if($LASTEXITCODE){throw 'SpinButton render failed'}
    }
    node reference/spin-input.cjs
    if($LASTEXITCODE){throw 'SpinButton input mismatch'}
    python reference/spin.py --themes
    if($LASTEXITCODE){throw 'SpinButton comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
