param([switch]$NativeOnly)
. "$PSScriptRoot/../tools/utf8.ps1"

$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
try{
    node tools/provider.cjs gallery/only-tour-themes.slint.in --check
    if($LASTEXITCODE){throw 'Stale provider bindings'}
    $dir='.local/tour-themes'
    if(!$NativeOnly){node reference/tour-themes.cjs
    if($LASTEXITCODE){throw 'React tour baseline failed'}}
    foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
        @{scheme=$case.scheme;brand=$case.brand;reverse=$case.rtl;count=$case.count;page=$case.page}|ConvertTo-Json -Depth 4|Write-VmUtf8 "$dir/sample.json"
        & .local/bin/slint-viewer.exe --edition 1.19 --style fluent --backend winit-skia-software --load-data "$dir/sample.json" --screenshot "$dir/native-$($case.id).png" gallery/only-tour-themes.slint
        if($LASTEXITCODE){throw 'Slint tour render failed'}
    }
    python reference/tour-themes.py
    if($LASTEXITCODE){throw 'Tour comparison failed'}
}finally{Pop-Location}
