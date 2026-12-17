param([switch]$Replay,[ValidateRange(0,4)][int]$Group=0)

. "$PSScriptRoot/../tools/utf8.ps1"
$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot
$viewer=if($env:SLINT_VIEWER){$env:SLINT_VIEWER}else{"$repo/.local/bin/slint-viewer.exe"}
$old=$env:SLINT_SCALE_FACTOR
try {
    Push-Location $repo
    $env:SLINT_SCALE_FACTOR='1'
    if(!$Replay){
        node reference/skeleton.cjs $Group
        if($LASTEXITCODE){throw 'Skeleton reference failed'}
    }
    $dir="$repo/.local/skeleton"
    if($Group){$dir+="-$Group"}
    foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
        $case|Select-Object scheme,rtl,reduced,phase,pulse,translucent|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
        & $viewer --edition 1.19 --style fluent --backend winit-skia-software --load-data "$dir/state.json" --screenshot "$dir/native-$($case.id).png" gallery/only-skeleton.slint
        if($LASTEXITCODE){throw 'Skeleton render failed'}
    }
    foreach($loading in 0,1){
        @{loading=[bool]$loading;phase=0.25}|ConvertTo-Json|Write-VmUtf8 "$dir/demo.json"
        & $viewer --edition 1.19 --style fluent --backend winit-skia-software --load-data "$dir/demo.json" --screenshot "$dir/demo-$loading.png" gallery/only-loading.slint
        if($LASTEXITCODE){throw 'Loading demo failed'}
    }
    python -I reference/skeleton.py $Group
    if($LASTEXITCODE){throw 'Skeleton comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
