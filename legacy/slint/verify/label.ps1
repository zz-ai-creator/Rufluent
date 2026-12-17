param([switch]$NativeOnly)
. "$PSScriptRoot/../tools/utf8.ps1"

$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
try{
    $dir='.local/label'
    if(!$NativeOnly){node reference/label.cjs
    if($LASTEXITCODE){throw 'React label baseline failed'}
    node reference/label.cjs --diagnose-grayscale
    if($LASTEXITCODE){throw 'React label diagnostic failed'}}
    node reference/label-input.cjs
    if($LASTEXITCODE){throw 'Label geometry or activation mismatch'}
    foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
        @{scheme=$case.scheme;rtl=$case.rtl}|ConvertTo-Json -Depth 4|Write-VmUtf8 "$dir/sample.json"
        & .local/bin/slint-viewer.exe --edition 1.19 --style fluent --backend winit-skia-software --load-data "$dir/sample.json" --screenshot "$dir/native-$($case.id).png" gallery/only-label.slint
        if($LASTEXITCODE){throw 'Slint label render failed'}
    }
    python reference/label.py
    if($LASTEXITCODE){throw 'Label comparison failed'}
}finally{Pop-Location}
