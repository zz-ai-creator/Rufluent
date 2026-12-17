
. "$PSScriptRoot/../tools/utf8.ps1"
$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot
$viewer=if($env:SLINT_VIEWER){$env:SLINT_VIEWER}else{"$repo/.local/bin/slint-viewer.exe"}
$dir=New-Item -Force -Type Directory "$repo/.local/skeleton"
$app=Start-Process $viewer -WorkingDirectory $repo -WindowStyle Hidden -ArgumentList "--edition 1.19 --style fluent --backend winit-skia-software verify/skeleton-live.slint" -PassThru -RedirectStandardError "$dir/live.log"
try{
    $timer=[Diagnostics.Stopwatch]::StartNew()
    $samples=while($timer.ElapsedMilliseconds -lt 9000){
        Start-Sleep -Milliseconds 5
        $app.Refresh()
        if($app.HasExited){throw (Read-VmUtf8 "$dir/live.log" -Raw)}
        if($app.MainWindowTitle -match '^Skeleton/(\d+)/(\d+)/(\d+)/(ok|fail)$'){
            if($Matches[4] -ne 'ok'){throw 'Context mismatch'}
            $ms=[int]$Matches[1]
            if($ms -ne $previous){
                [pscustomobject]@{ms=$ms;wave=[int]$Matches[2];pulse=[int]$Matches[3]}
                $previous=$ms
            }
            if($ms -ge 7000){break}
        }
    }
    $samples|Export-Csv "$dir/live.csv" -NoTypeInformation
    if($previous -lt 7000){throw 'Timing sample incomplete'}
    foreach($mode in 'wave','pulse'){
        $expected=if($mode -eq 'wave'){3000}else{1000}
        $wraps=@(for($i=1;$i -lt $samples.Count;$i++){
            if($samples[$i].ms -lt 6400 -and $samples[$i-1].$mode -gt $samples[$i].$mode){$samples[$i].ms}
        })
        if($wraps.Count -ne 6000/$expected){throw "Missing $mode cycles"}
        for($i=0;$i -lt $wraps.Count;$i++){
            if([Math]::Abs($wraps[$i]-($i+1)*$expected) -gt 50){throw "$mode timing mismatch $wraps"}
        }
        if($samples|Where-Object {$_.ms -gt 6600 -and $_.$mode -ne 0}){throw "$mode not stopped"}
        "$mode wraps $wraps ms"
    }
}finally{if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
