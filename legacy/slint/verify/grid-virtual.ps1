param([switch]$Replay)
$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
$old=$env:SLINT_SCALE_FACTOR
try{
    $env:SLINT_SCALE_FACTOR='1'
    if(!$Replay){
        node reference/grid-window.cjs
        if($LASTEXITCODE){throw 'React capture failed'}
    }
    $dir='.local/grid-virtual'
    $viewer=if($env:SLINT_VIEWER){$env:SLINT_VIEWER}else{'.local/bin/slint-viewer.exe'}
    foreach($i in 0..107){
        & $viewer --edition 1.19 --style fluent --backend winit-skia-software --load-data "$dir/$i.json" --screenshot "$dir/native-$i.png" gallery/only-grid-virtual.slint
        if($LASTEXITCODE){throw 'Render failed'}
    }
    python reference/grid-virtual.py
    if($LASTEXITCODE){throw 'Window mismatch'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
