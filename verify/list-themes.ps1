param([switch]$Replay,[switch]$Wrap)
. "$PSScriptRoot/../tools/utf8.ps1"

$flags=if($Wrap){"--wrap"}else{""}
$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot
$viewer=if($env:SLINT_VIEWER){$env:SLINT_VIEWER}else{"$repo/.local/bin/slint-viewer.exe"}
$old=$env:SLINT_SCALE_FACTOR
try {
    Push-Location $repo
    $env:SLINT_SCALE_FACTOR='1'
    if(!$Replay){
        node reference/list-themes.cjs $flags
        if($LASTEXITCODE){throw 'List reference failed'}
    }
    $dir="$repo/.local/list-themes"
    if($Wrap){$dir="$repo/.local/list-wrap"}
    foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
        @{wrapped=[bool]$Wrap;scheme=$case.scheme;rtl=$case.rtl;mode=$case.mode;composite=$case.composite;'with-actions'=$case.actions}|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
        & $viewer --edition 1.19 --style fluent --backend winit-skia-software --load-data "$dir/state.json" --screenshot "$dir/native-$($case.id).png" "gallery/only-list.slint"
        if($LASTEXITCODE){throw 'List render failed'}
    }
    node reference/list-input.cjs $flags
    $inputCode=$LASTEXITCODE
    python reference/list-themes.py $flags
    if($LASTEXITCODE -or $inputCode){throw 'List comparison or input failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
