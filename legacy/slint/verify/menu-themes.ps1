param([switch]$Replay)
$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
$old=$env:SLINT_SCALE_FACTOR
try{
    $env:SLINT_SCALE_FACTOR='1'
    node tools/provider.cjs gallery/only-menu-themes.slint.in --check
    if($LASTEXITCODE){throw 'Stale template'}
    if(!$Replay){
        node reference/menu-themes.cjs
        if($LASTEXITCODE){throw 'React capture failed'}
    }
    $dir='.local/menu-themes'
    $viewer=if($env:SLINT_VIEWER){$env:SLINT_VIEWER}else{'.local/bin/slint-viewer.exe'}
    foreach($i in 0..35){
        & $viewer --edition 1.19 --style fluent --backend winit-skia-software --load-data "$dir/$i.json" --screenshot "$dir/native-$i.png" gallery/only-menu-themes.slint
        if($LASTEXITCODE){throw 'Render failed'}
    }
    foreach($id in 0,2,4,6,28,30){
        node reference/menu-themes-input.cjs $id
        if($LASTEXITCODE){throw 'Menu interaction mismatch'}
    }
    if($Replay){node reference/menu-order.cjs --native}else{node reference/menu-order.cjs}
    if($LASTEXITCODE){throw 'Menu grouped values mismatch'}
    python reference/menu-themes.py
    if($LASTEXITCODE){throw 'Window mismatch'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
