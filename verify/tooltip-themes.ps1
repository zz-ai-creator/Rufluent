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
        node reference/tooltip-themes.cjs
        if($LASTEXITCODE){throw 'Tooltip reference failed'}
    }
    $dir="$repo/.local/tooltip-themes"
    node reference/tooltip-boxes.cjs
    if($LASTEXITCODE){throw "Geometry failed"}
    foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
        $case.cfg|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
        & $viewer --edition 1.19 --style fluent --backend winit-skia-software --load-data "$dir/state.json" --screenshot "$dir/native-$($case.id).png" gallery/only-tooltip.slint
        if($LASTEXITCODE){throw 'Tooltip render failed'}
    }
    python reference/tooltip-themes.py
    if($LASTEXITCODE){throw 'Tooltip comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
