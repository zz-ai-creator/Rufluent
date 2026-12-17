param([switch]$Replay,[switch]$Dropdown)
$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
$old=$env:SLINT_SCALE_FACTOR
try{
    $env:SLINT_SCALE_FACTOR='1'
    $flags=@()
    if($Dropdown){$flags+='--dropdown'}
    if(!$Replay){
        node reference/combo-themes.cjs @flags
        if($LASTEXITCODE){throw 'React capture failed'}
    }
    if(!$Replay -and !$Dropdown){
        node reference/combo-placement.cjs
        if($LASTEXITCODE){throw 'Placement capture failed'}
    }
    if(!$Dropdown){node reference/combo-placement-input.cjs
    if($LASTEXITCODE){throw 'Placement mismatch'}}
    $dir=if($Dropdown){'.local/dropdown-themes'}else{'.local/combo-themes'}
    $viewer=if($env:SLINT_VIEWER){$env:SLINT_VIEWER}else{'.local/bin/slint-viewer.exe'}
    foreach($i in 0..35){
        & $viewer --edition 1.19 --style fluent --backend winit-skia-software --load-data "$dir/$i.json" --screenshot "$dir/native-$i.png" gallery/only-combo-themes.slint
        if($LASTEXITCODE){throw 'Render failed'}
    }
    python -I reference/combo-themes.py @flags
    if($LASTEXITCODE){throw 'Window mismatch'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
