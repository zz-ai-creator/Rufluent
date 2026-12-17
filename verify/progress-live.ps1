
. "$PSScriptRoot/../tools/utf8.ps1"
$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot
$viewer=if($env:SLINT_VIEWER){$env:SLINT_VIEWER}else{"$repo/.local/bin/slint-viewer.exe"}
$dir=New-Item -Force -Type Directory "$repo/.local/progress"
$app=Start-Process $viewer -WorkingDirectory $repo -WindowStyle Hidden -ArgumentList "--edition 1.19 --style fluent --backend winit-skia-software verify/progress-live.slint" -PassThru -RedirectStandardError "$dir/live.log"
try{
    $timer=[Diagnostics.Stopwatch]::StartNew()
    $samples=while($timer.ElapsedMilliseconds -lt 5000){
        Start-Sleep -Milliseconds 5
        $app.Refresh()
        if($app.HasExited){throw (Read-VmUtf8 "$dir/live.log" -Raw)}
        if($app.MainWindowTitle -match '^Progress/(\d+)/(\d+)/(\d+)$'){
            $ms=[int]$Matches[1]
            if($ms -ne $previous){
                [pscustomobject]@{ms=$ms;value=[int]$Matches[2];threshold=[int]$Matches[3]}
                $previous=$ms
            }
            if($ms -ge 1300){break}
        }
    }
    $samples|Export-Csv "$dir/live.csv" -NoTypeInformation
    $ramp=@($samples|Where-Object {$_.value -gt 0 -and $_.value -lt 10000})
    $full=$samples|Where-Object value -eq 10000|Select-Object -First 1
    $reset=$samples|Where-Object {$_.ms -ge 1100 -and $_.value -eq 0 -and $_.threshold -eq 100}|Select-Object -First 1
    if($ramp.Count -lt 6 -or $full.ms -lt 790 -or $full.ms -gt 865 -or !$reset -or $reset.ms -gt 1150){throw "Unexpected progress timing, inspect live.csv"}
    for($i=1;$i -lt $ramp.Count;$i++){if($ramp[$i].value -lt $ramp[$i-1].value){throw 'Progress reversed'}}
    "Ramp samples $($ramp.Count), full at $($full.ms) ms, reset at $($reset.ms) ms"
}finally{if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
