param([switch]$Themes,[switch]$Replay)
. "$PSScriptRoot/../tools/utf8.ps1"

$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot
$viewer=if($env:SLINT_VIEWER){$env:SLINT_VIEWER}else{"$repo/.local/bin/slint-viewer.exe"}
$old=$env:SLINT_SCALE_FACTOR
try {
    Push-Location $repo
    $env:SLINT_SCALE_FACTOR='1'
    $opts=@()
    if($Themes){$opts+='--themes'}
    if(!$Replay){
        node reference/progress.cjs @opts
        if($LASTEXITCODE){throw 'Progress reference failed'}
    }
    $dir="$repo/.local/progress"
    if($Themes){$dir+="-themes"}
    foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
        $case|Select-Object scheme,dark,rtl,reduced,phase,@{Name="testing";Expression={$true}}|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
        & $viewer --edition 1.19 --style fluent --backend winit-skia-software --load-data "$dir/state.json" --screenshot "$dir/native-$($case.id).png" gallery/only-progress.slint
        if($LASTEXITCODE){throw 'Progress render failed'}
    }
    python reference/progress.py @opts
    if($LASTEXITCODE){throw 'Progress comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
