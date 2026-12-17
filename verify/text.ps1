
. "$PSScriptRoot/../tools/utf8.ps1"
$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
$old=$env:SLINT_SCALE_FACTOR
try {
    $env:SLINT_SCALE_FACTOR='1'
    $viewer=if($env:SLINT_VIEWER){$env:SLINT_VIEWER}else{'.local/bin/slint-viewer.exe'}
    node reference/text.cjs
    if($LASTEXITCODE){throw 'React text failed'}
    node reference/text.cjs --grayscale
    if($LASTEXITCODE){throw 'React grayscale failed'}
    foreach($case in (Read-VmUtf8 .local/text/tests.json -Raw|ConvertFrom-Json)){
        $case|Select-Object family,scheme|ConvertTo-Json|Write-VmUtf8 .local/text/data.json
        & $viewer --edition 1.19 --style fluent --backend winit-skia-software --load-data .local/text/data.json --screenshot ".local/text/native-$($case.id).png" gallery/only-text.slint
        if($LASTEXITCODE){throw 'Native text failed'}
    }
    python reference/text.py
    if($LASTEXITCODE){throw 'Text comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
