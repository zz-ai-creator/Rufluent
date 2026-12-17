param([switch]$NativeOnly)
. "$PSScriptRoot/../tools/utf8.ps1"

$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
try{
    $dir='.local/teaching'
    if(!$NativeOnly){node reference/teaching.cjs
    if($LASTEXITCODE){throw 'React teaching baseline failed'}}
    foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
        $case|Select-Object dark,brand,rtl,vertical|ConvertTo-Json -Depth 4|Write-VmUtf8 "$dir/sample.json"
        & .local/bin/slint-viewer.exe --edition 1.19 --style fluent --backend winit-skia-software --load-data "$dir/sample.json" --screenshot "$dir/native-$($case.id).png" gallery/only-teaching.slint
        if($LASTEXITCODE){throw 'Slint teaching render failed'}
    }
    node reference/teaching-input.cjs
    if($LASTEXITCODE){throw 'Teaching input failed'}
    python reference/teaching.py
    if($LASTEXITCODE){throw 'Teaching comparison failed'}
}finally{Pop-Location}
