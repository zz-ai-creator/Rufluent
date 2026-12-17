param([ValidateSet('tags','interaction-tags')]$Page='tags',[switch]$Replay)
. "$PSScriptRoot/../tools/utf8.ps1"

$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot
$viewer=if($env:SLINT_VIEWER){$env:SLINT_VIEWER}else{"$repo/.local/bin/slint-viewer.exe"}
$old=$env:SLINT_SCALE_FACTOR
try {
    Push-Location $repo
    $env:SLINT_SCALE_FACTOR='1'
    if(!$Replay){
        node reference/tag-themes.cjs $Page
        if($LASTEXITCODE){throw 'Tag reference failed'}
    }
    $dir="$repo/.local/$Page-themes"
    foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
        $case|Select-Object scheme,rtl,circular|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
        & $viewer --edition 1.19 --style fluent --backend winit-skia-software --load-data "$dir/state.json" --screenshot "$dir/native-$($case.id).png" "gallery/only-$Page.slint"
        if($LASTEXITCODE){throw 'Tag render failed'}
    }
    python reference/tag-themes.py $Page
    if($LASTEXITCODE){throw 'Tag comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
