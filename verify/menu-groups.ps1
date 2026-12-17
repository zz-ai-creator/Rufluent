param([switch]$Replay)
$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
$old=$env:SLINT_SCALE_FACTOR
try{
    $env:SLINT_SCALE_FACTOR='1'
    node tools/provider.cjs gallery/only-menu-groups.slint.in --check
    if($LASTEXITCODE){throw 'Stale template'}
    if(!$Replay){
        node reference/menu-groups.cjs
        if($LASTEXITCODE){throw 'React capture failed'}
    }
    $dir='.local/menu-groups'
    $viewer=if($env:SLINT_VIEWER){$env:SLINT_VIEWER}else{'.local/bin/slint-viewer.exe'}
    foreach($i in 0..35){
        & $viewer --edition 1.19 --style fluent --backend winit-skia-software --load-data "$dir/$i.json" --screenshot "$dir/native-$i.png" gallery/only-menu-groups.slint
        if($LASTEXITCODE){throw 'Render failed'}
    }
    node reference/menu-groups-input.cjs
    if($LASTEXITCODE){throw "Menu group context mismatch"}
    python reference/menu-groups.py
    if($LASTEXITCODE){throw 'Window mismatch'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
