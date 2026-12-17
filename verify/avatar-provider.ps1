$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
$old=$env:SLINT_SCALE_FACTOR
try{
    $env:SLINT_SCALE_FACTOR='1'
    node tools/provider.cjs gallery/only-avatar-provider.slint.in --check
    if($LASTEXITCODE){throw 'Stale template'}
    node reference/avatar-provider.cjs
    if($LASTEXITCODE){throw 'React capture failed'}
    $viewer=if($env:SLINT_VIEWER){$env:SLINT_VIEWER}else{'.local/bin/slint-viewer.exe'}
    $dir='.local/avatar-provider'
    foreach($i in 0..17){
        & $viewer --edition 1.19 --style fluent --backend winit-skia-software --load-data "$dir/$i.json" --screenshot "$dir/native-$i.png" gallery/only-avatar-provider.slint
        if($LASTEXITCODE){throw 'Render failed'}
    }
    python reference/avatar-provider.py
    if($LASTEXITCODE){throw 'Mismatch'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
