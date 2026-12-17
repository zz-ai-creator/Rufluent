
. "$PSScriptRoot/../tools/utf8.ps1"
$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
$old=$env:SLINT_SCALE_FACTOR
try {
    $env:SLINT_SCALE_FACTOR='1'
    node tools/provider.cjs gallery/only-rating-provider.slint.in --check
    if($LASTEXITCODE){throw 'Stale provider'}
    $dir='.local/rating-provider'
    New-Item -ItemType Directory -Force $dir | Out-Null
    $viewer=if($env:SLINT_VIEWER){$env:SLINT_VIEWER}else{'.local/bin/slint-viewer.exe'}
    foreach($i in 0..7){
        @{rtl=[bool]($i -band 1); interactive=[bool]($i -band 2);compact=[bool]($i -band 4)}|ConvertTo-Json|Write-VmUtf8 "$dir/data.json"
        & $viewer --edition 1.19 --style fluent --backend winit-skia-software --load-data "$dir/data.json" --screenshot "$dir/$i.png" gallery/only-rating-provider.slint
        if($LASTEXITCODE){throw 'Render failed'}
    }
    node reference/rating.cjs
    if($LASTEXITCODE){throw "React RTL failed"}
    python reference/rating-provider.py
    if($LASTEXITCODE){throw 'Provider mismatch'}
    node reference/rating-provider.cjs
    if($LASTEXITCODE){throw 'Event mismatch'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
