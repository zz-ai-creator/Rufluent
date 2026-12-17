param([switch]$NativeOnly)
. "$PSScriptRoot/../tools/utf8.ps1"

$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
try{
    node reference/field-context.cjs
    if($LASTEXITCODE){throw 'Field context failed'}
    node tools/provider.cjs gallery/only-field-themes.slint.in --check
    if($LASTEXITCODE){throw 'Stale provider bindings'}
    $dir='.local/field-themes'
    if(!$NativeOnly){node reference/field-themes.cjs
    if($LASTEXITCODE){throw 'React tour baseline failed'}}
    foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
        @{start=$case.start;appearance=$case.style}|ConvertTo-Json -Depth 4|Write-VmUtf8 "$dir/sample.json"
        & .local/bin/slint-viewer.exe --edition 1.19 --style fluent --backend winit-skia-software --load-data "$dir/sample.json" --screenshot "$dir/native-$($case.id).png" gallery/only-field-themes.slint
        if($LASTEXITCODE){throw 'Slint field render failed'}
    }
    python reference/field-themes.py
    if($LASTEXITCODE){throw 'Field comparison failed'}
}finally{Pop-Location}
