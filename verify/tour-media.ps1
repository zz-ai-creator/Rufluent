param([switch]$NativeOnly)
. "$PSScriptRoot/../tools/utf8.ps1"

$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
try{
    $dir='.local/tour-media'
    if(!$NativeOnly){node reference/tour-media.cjs
    if($LASTEXITCODE){throw 'React tour baseline failed'}}
    foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
        @{dark=$case.dark;brand=$case.brand;rtl=$case.rtl;offset=$case.offset;count=$case.count;page=$case.page;media=$true;panel=$case.width}|ConvertTo-Json -Depth 4|Write-VmUtf8 "$dir/sample.json"
        & .local/bin/slint-viewer.exe --edition 1.19 --style fluent --backend winit-skia-software --load-data "$dir/sample.json" --screenshot "$dir/native-$($case.id).png" gallery/only-tour.slint
        if($LASTEXITCODE){throw 'Slint tour render failed'}
    }
    node reference/tour-input.cjs
    if($LASTEXITCODE){throw 'Media input failed'}
    python reference/tour-media.py
    if($LASTEXITCODE){throw 'Tour comparison failed'}
}finally{Pop-Location}
