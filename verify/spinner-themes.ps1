
. "$PSScriptRoot/../tools/utf8.ps1"
$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot
$viewer=if($env:SLINT_VIEWER){$env:SLINT_VIEWER}else{"$repo/.local/bin/slint-viewer.exe"}
$old=$env:SLINT_SCALE_FACTOR
try {
    Push-Location $repo
    $env:SLINT_SCALE_FACTOR='1'
    node reference/spinner.cjs --themes
    if($LASTEXITCODE){throw 'Spinner reference failed'}
    node reference/spinner.cjs --themes --grayscale
    if($LASTEXITCODE){throw 'Spinner grayscale reference failed'}
    node reference/spinner-fonts.cjs
    if($LASTEXITCODE){throw 'Spinner typography mismatch'}
    $dir="$repo/.local/spinner-themes"
    foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
        $case|Select-Object scheme,dark,rtl,reduced,phase|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
        & $viewer --edition 1.19 --style fluent --backend winit-skia-software --load-data "$dir/state.json" --screenshot "$dir/native-$($case.id).png" gallery/only-spinner.slint
        if($LASTEXITCODE){throw 'Spinner render failed'}
    }
    python reference/spinner-themes.py
    if($LASTEXITCODE){throw 'Spinner comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
