
. "$PSScriptRoot/../tools/utf8.ps1"
$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot
$viewer=if($env:SLINT_VIEWER){$env:SLINT_VIEWER}else{"$repo/.local/bin/slint-viewer.exe"}
$dir=New-Item -Force -Type Directory "$repo/.local/spinner"
$app=Start-Process $viewer -WorkingDirectory $repo -WindowStyle Hidden -ArgumentList "--edition 1.19 --style fluent --backend winit-skia-software verify/spinner-live.slint" -PassThru -RedirectStandardError "$dir/live.log"
try{
    $timer=[Diagnostics.Stopwatch]::StartNew()
    $samples=while($timer.ElapsedMilliseconds -lt 5000){
        Start-Sleep -Milliseconds 5
        $app.Refresh()
        if($app.HasExited){throw (Read-VmUtf8 "$dir/live.log" -Raw)}
        if($app.MainWindowTitle -match '^Spinner/(\d+)/(\d+)/(\d+)$'){
            $ms=[int]$Matches[1]
            if($ms -ne $previous){
                [pscustomobject]@{ms=$ms;normal=[int]$Matches[2];reduced=[int]$Matches[3]}
                $previous=$ms
            }
            if($ms -ge 4000){break}
        }
    }
    $samples|Export-Csv "$dir/live.csv" -NoTypeInformation
    $first=$samples|Where-Object normal -le 10000|Select-Object -First 1
    if(!$first -or $first.ms -lt 400 -or $first.ms -gt 455 -or $samples[0].normal -ne 20000){throw 'Delay mismatch'}
    foreach($mode in 'normal','reduced'){
        $wraps=for($i=1;$i -lt $samples.Count;$i++){
            $last=$samples[$i-1].$mode
            if($last -le 10000 -and $last -gt $samples[$i].$mode){$samples[$i].ms}
        }
        $expected=if($mode -eq 'normal'){1500}else{1800}
        if($wraps.Count -ne 2 -or [Math]::Abs($wraps[1]-$wraps[0]-$expected) -gt 45){throw "$mode timing mismatch $wraps"}
        "$mode first shown at $($first.ms) ms (delayed spinner), wraps $wraps ms"
    }
}finally{if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
