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
        foreach($name in 'card','card-action'){
            node "reference/$name.cjs" --themes
            if($LASTEXITCODE){throw "React $name failed"}
        }
    }
    node reference/card-input.cjs --themes
    if($LASTEXITCODE){throw 'Card input mismatch'}
    $dir="$repo/.local/card-action-input"
    foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
        foreach($state in 'base','clicked'){
            @{scheme=$case.scheme;rtl=$case.rtl;expanded=($state -eq 'clicked')}|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
            & $viewer --edition 1.19 --style fluent --backend winit-skia-software --load-data "$dir/state.json" --screenshot "$dir/native-$($case.id)-$state.png" "gallery/only-card-action.slint"
            if($LASTEXITCODE){throw 'Card render failed'}
        }
    }
    python reference/card-action.py --themes
    if($LASTEXITCODE){throw 'Card comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
