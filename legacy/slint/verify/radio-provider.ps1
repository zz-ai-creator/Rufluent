param([switch]$NativeOnly)
. "$PSScriptRoot/../tools/utf8.ps1"

$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
try{
    node reference/field-context.cjs
    if($LASTEXITCODE){throw 'Field context failed'}
    node tools/provider.cjs gallery/only-radio-provider.slint.in --check
    if($LASTEXITCODE){throw 'Stale provider bindings'}
    $dir='.local/radio-provider'
    if(!$NativeOnly){node reference/radio-provider.cjs
    if($LASTEXITCODE){throw 'React radio baseline failed'}}
    foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
        @{scheme=$case.scheme;reverse=$case.reverse;disabled=$case.disabled;value=$case.value}|ConvertTo-Json -Depth 4|Write-VmUtf8 "$dir/sample.json"
        & .local/bin/slint-viewer.exe --edition 1.19 --style fluent --backend winit-skia-software --load-data "$dir/sample.json" --screenshot "$dir/native-$($case.id).png" gallery/only-radio-provider.slint
        if($LASTEXITCODE){throw 'Slint radio render failed'}
    }
    node reference/radio-provider-input.cjs
    if($LASTEXITCODE){throw 'Radio behavior failed'}
    python reference/radio-provider.py
    if($LASTEXITCODE){throw 'Radio comparison failed'}
}finally{Pop-Location}
