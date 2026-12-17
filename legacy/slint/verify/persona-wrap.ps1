
. "$PSScriptRoot/../tools/utf8.ps1"
$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot
$viewer=if($env:SLINT_VIEWER){$env:SLINT_VIEWER}else{"$repo/.local/bin/slint-viewer.exe"}
$old=$env:SLINT_SCALE_FACTOR
try {
    Push-Location $repo
    $env:SLINT_SCALE_FACTOR='1'
    node reference/persona-languages.cjs
    if($LASTEXITCODE){throw 'Persona localized layout mismatch'}
    node reference/persona-mixed.cjs
    if($LASTEXITCODE){throw 'Persona mixed text mismatch'}
    node reference/persona-wrap.cjs
    if($LASTEXITCODE){throw 'Persona reference failed'}
    node reference/persona-wrap.cjs --grayscale
    if($LASTEXITCODE){throw 'Grayscale rendering control failed'}
    $dir="$repo/.local/persona-wrap"
    foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
        $case|Select-Object dark,rtl,custom,@{Name="measure";Expression={$true}}|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
        & $viewer --edition 1.19 --style fluent --backend winit-skia-software --load-data "$dir/state.json" --screenshot "$dir/native-$($case.id).png" gallery/only-persona-wrap.slint
        if($LASTEXITCODE){throw 'Persona render failed'}
    }
    python reference/persona-wrap.py
    if($LASTEXITCODE){throw 'Persona comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
