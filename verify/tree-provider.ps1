param([switch]$Replay)
$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
$old=$env:SLINT_SCALE_FACTOR
try{
    $env:SLINT_SCALE_FACTOR='1'
    node tools/provider.cjs gallery/only-tree-provider.slint.in
    if($LASTEXITCODE){throw 'Generation failed'}
    if(!$Replay){
        node reference/tree-provider.cjs
        if($LASTEXITCODE){throw 'React capture failed'}
    }
    $dir='.local/tree-provider'
    $viewer=if($env:SLINT_VIEWER){$env:SLINT_VIEWER}else{'.local/bin/slint-viewer.exe'}
    foreach($i in 0..23){
        & $viewer --edition 1.19 --style fluent --backend winit-skia-software --load-data "$dir/$i.json" --screenshot "$dir/native-$i.png" gallery/only-tree-provider.slint
        if($LASTEXITCODE){throw 'Render failed'}
    }
    node reference/tree-provider-input.cjs
    if($LASTEXITCODE){throw 'Pointer mismatch'}
    python reference/tree-provider.py
    if($LASTEXITCODE){throw 'Window mismatch'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
