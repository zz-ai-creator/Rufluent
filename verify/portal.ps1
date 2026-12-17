param([switch]$Replay)
$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
$old=$env:SLINT_SCALE_FACTOR
try {
    $env:SLINT_SCALE_FACTOR='1'
    node tools/provider.cjs gallery/only-portal.slint.in --check
    if($LASTEXITCODE){throw 'Portal source stale'}
    if(!$Replay){
        node reference/portal.cjs
        if($LASTEXITCODE){throw 'React capture failed'}
    }
    node reference/portal-input.cjs
    if($LASTEXITCODE){throw 'Portal interaction mismatch'}
    $viewer=if($env:SLINT_VIEWER){$env:SLINT_VIEWER}else{'.local/bin/slint-viewer.exe'}
    $d='.local/portal'
    foreach($i in 0..17){
        & $viewer --edition 1.19 --style fluent --backend winit-skia-software --load-data "$d/$i.json" --screenshot "$d/native-$i.png" gallery/only-portal.slint
        if($LASTEXITCODE){throw 'Render failed'}
    }
    python -I reference/portal.py
    if($LASTEXITCODE){throw 'Portal appearance mismatch'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
