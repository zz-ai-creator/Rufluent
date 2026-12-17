param([switch]$Replay)
$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
$old=$env:SLINT_SCALE_FACTOR
try{
    $env:SLINT_SCALE_FACTOR='1'
    node tools/provider.cjs gallery/only-listbox-provider.slint.in --check
    if($LASTEXITCODE){throw 'Stale template'}
    if(!$Replay){
        node reference/listbox-provider.cjs
        if($LASTEXITCODE){throw 'React capture failed'}
    }
    $dir='.local/listbox-provider'
    $viewer=if($env:SLINT_VIEWER){$env:SLINT_VIEWER}else{'.local/bin/slint-viewer.exe'}
    foreach($i in 0..71){
        & $viewer --edition 1.19 --style fluent --backend winit-skia-software --load-data "$dir/$i.json" --screenshot "$dir/native-$i.png" gallery/only-listbox-provider.slint
        if($LASTEXITCODE){throw 'Render failed'}
    }
    node reference/listbox-provider-input.cjs
    if($LASTEXITCODE){throw "Listbox state mismatch"}
    python reference/listbox-provider.py
    if($LASTEXITCODE){throw 'Window mismatch'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
