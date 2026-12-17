param([switch]$Replay)
. "$PSScriptRoot/../tools/utf8.ps1"
$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot
$viewer=if($env:SLINT_VIEWER){$env:SLINT_VIEWER}else{"$repo/.local/bin/slint-viewer.exe"}
$old=$env:SLINT_SCALE_FACTOR
try{
    Push-Location $repo
    $env:SLINT_SCALE_FACTOR='1'
    if(!$Replay){
        node reference/drawer-motion.cjs
        if($LASTEXITCODE){throw 'Drawer motion capture failed'}
        node reference/drawer-reverse.cjs
        if($LASTEXITCODE){throw 'Drawer reversal capture failed'}
        node reference/drawer-motion.cjs --frames
        if($LASTEXITCODE){throw 'Drawer frame capture failed'}
    }
    node reference/drawer-motion-input.cjs --reverse
    if($LASTEXITCODE){throw 'Drawer motion mismatch'}
    $dir="$repo/.local/drawer-motion"
    $source=(Read-VmUtf8 gallery/only-drawer.slint -Raw).Replace('../','../../').Replace('private property <bool> opened: true;', 'in property <bool> opened; in property <int> ms;').Replace('opened = false;', '').Replace('root.opened = true;', '').Replace('drawer := RDrawer {','drawer := RDrawer { sample-time: root.ms*1ms;')
    Write-VmUtf8 "$dir/probe.slint" $source
    foreach($case in (Read-VmUtf8 "$dir/frames.json" -Raw|ConvertFrom-Json)){
        foreach($frame in $case.framesAt){
            @{scheme=$case.scheme;rtl=$case.rtl;overlay=$case.overlay;opened=$case.enter;ms=$frame.ms;'at-end'=$case.position -eq 'end';bottom=$case.position -eq 'bottom'}|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
            & $viewer --edition 1.19 --style fluent --backend winit-skia-software --load-data "$dir/state.json" --screenshot "$dir/native-$($frame.n).png" "$dir/probe.slint"
            if($LASTEXITCODE){throw 'Drawer frame render failed'}
        }
    }
    python reference/drawer-frames.py
    if($LASTEXITCODE){throw 'Drawer frame mismatch'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
