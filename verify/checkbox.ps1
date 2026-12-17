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
        node reference/checkbox.cjs
        if($LASTEXITCODE){throw 'Checkbox reference failed'}
    }
    $dir="$repo/.local/checkbox"
    foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
        $case|Select-Object scheme,rtl|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
        & $viewer --edition 1.19 --style fluent --backend winit-skia-software --load-data "$dir/state.json" --screenshot "$dir/native-$($case.id).png" gallery/only-checkbox.slint
        if($LASTEXITCODE){throw 'Checkbox render failed'}
    }
    node reference/checkbox-input.cjs
    if($LASTEXITCODE){throw 'Checkbox input failed'}
    python -I reference/checkbox.py
    if($LASTEXITCODE){throw 'Checkbox comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
