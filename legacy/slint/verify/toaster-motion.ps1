param([switch]$Interrupted,[switch]$Replay)
. "$PSScriptRoot/../tools/utf8.ps1"
$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot
$viewer=if($env:SLINT_VIEWER){$env:SLINT_VIEWER}else{"$repo/.local/bin/slint-viewer.exe"}
$old=$env:SLINT_SCALE_FACTOR
try {
    Push-Location $repo
    $env:SLINT_SCALE_FACTOR='1'
    $suite=if($Interrupted){'toaster-interrupt'}else{'toaster-motion'}
    if(!$Replay){
        node "reference/$suite.cjs"
        if($LASTEXITCODE){throw 'Toaster motion reference failed'}
    }
    $dir="$repo/.local/$suite"
    foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
        $case|Select-Object reduced,closing,ms,@{Name="cut";Expression={[int]$_.cut}}|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
        & $viewer --edition 1.19 --style fluent --backend winit-skia-software --load-data "$dir/state.json" --screenshot "$dir/native-$($case.id).png" verify/toaster-motion.slint
        if($LASTEXITCODE){throw 'Toaster motion render failed'}
    }
    if(!$Interrupted){ & "$PSScriptRoot/toaster-phases.ps1" }
    python reference/toaster-motion.py $suite
    if($LASTEXITCODE){throw 'Toaster motion comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
