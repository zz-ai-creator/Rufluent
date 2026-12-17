param([switch]$Replay)
. "$PSScriptRoot/../tools/utf8.ps1"

$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot
$viewer=if($env:SLINT_VIEWER){$env:SLINT_VIEWER}else{"$repo/.local/bin/slint-viewer.exe"}
$old=$env:SLINT_SCALE_FACTOR
try {
    Push-Location $repo
    $env:SLINT_SCALE_FACTOR='1'
    if(!$Replay){
        node reference/toolbar-themes.cjs
        if($LASTEXITCODE){throw 'Toolbar reference failed'}
    }
    $dir="$repo/.local/toolbar-themes"
    foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
        $case|Select-Object scheme,rtl,scale,vertical|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
        & $viewer --edition 1.19 --style fluent --backend winit-skia-software --load-data "$dir/state.json" --screenshot "$dir/native-$($case.id).png" "gallery/only-toolbar.slint"
        if($LASTEXITCODE){throw 'Toolbar render failed'}
    }
    $tile=(Read-VmUtf8 'gallery/only-toolbar.slint' -Raw).Replace('../','../../').Replace('export component ToolbarGallery inherits Window','component ToolbarGallery inherits Rectangle').Replace('    title:', '    private property <string> status:')
    $tile += @"
export component ThemeGrid inherits Window {
    width: 800px; height: 900px;
    in property <int> slot: -1;
    if slot >= 0: ToolbarGallery {
        x: root.slot >= 9 ? 400px : 0px;
        y: mod(root.slot,9)*100px;
        rtl: root.slot >= 9;
        scheme: self.rtl ? 17 - root.slot : root.slot;
        scale: self.rtl ? 2 : 1;
    }
    for i in (slot < 0 ? 9 : 0): ToolbarGallery { y: i*100px; x: 0px; scheme: i; }
    for j in (slot < 0 ? 9 : 0): ToolbarGallery { y: j*100px; x: 400px; scheme: 8 - j; rtl: true; scale: 2; }
}
"@
    Write-VmUtf8 "$dir/grid.slint" $tile
    & $viewer --edition 1.19 --style fluent --backend winit-skia-software --screenshot "$dir/grid.png" "$dir/grid.slint"
    if($LASTEXITCODE){throw 'Toolbar theme grid failed'}
    foreach($slot in 0..17){
        @{slot=$slot}|ConvertTo-Json|Write-VmUtf8 "$dir/solo.json"
        & $viewer --edition 1.19 --style fluent --backend winit-skia-software --load-data "$dir/solo.json" --screenshot "$dir/solo-$slot.png" "$dir/grid.slint"
        if($LASTEXITCODE){throw 'Toolbar isolation render failed'}
    }
    node reference/toolbar-input.cjs
    if($LASTEXITCODE){throw 'Toolbar input mismatch'}
    python reference/toolbar-themes.py
    if($LASTEXITCODE){throw 'Toolbar comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
