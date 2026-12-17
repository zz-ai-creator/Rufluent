
. "$PSScriptRoot/../tools/utf8.ps1"
$ErrorActionPreference='Stop'
$FocusOnly=$true
. "$PSScriptRoot/window-input.ps1"
$repo=Split-Path $PSScriptRoot
$viewer=if($env:SLINT_VIEWER){$env:SLINT_VIEWER}else{"$repo/.local/bin/slint-viewer.exe"}
$dir=New-Item -Force -Type Directory "$repo/.local/toaster"
$react=Read-VmUtf8 "$dir/behavior.json" -Raw|ConvertFrom-Json
$order=$react.order -join ''
$oldScale=$env:SLINT_SCALE_FACTOR
$env:SLINT_SCALE_FACTOR="1"
$app=Start-Process $viewer -WorkingDirectory $repo -WindowStyle Hidden -ArgumentList "--edition 1.19 --style fluent --backend winit-skia-software verify/toaster-live.slint" -PassThru -RedirectStandardOutput "$dir/out.log" -RedirectStandardError "$dir/live.log"
try{
    $timer=[Diagnostics.Stopwatch]::StartNew()
    $previous=''
    $hovered=$false
    $samples=while($timer.ElapsedMilliseconds -lt 6500){
        Start-Sleep -Milliseconds 10
        $app.Refresh()
        if($app.HasExited){throw (Read-VmUtf8 "$dir/live.log" -Raw)}
        $line=$app.MainWindowTitle
        if($line -ne $previous){$line;$previous=$line}
        if($line -match "^Queue/$order/8/1/0/" -and !$hovered){
            $h=$app.MainWindowHandle
            Start-Sleep -Milliseconds 120
            Send-Pointer 512 1 1
            Send-Pointer 512 240 240
            # Capture keeps Windows from synthesizing an immediate leave for a posted move.
            Send-Pointer 513 240 240 1
            Send-Pointer 512 241 240 1
            Start-Sleep -Milliseconds 1100
            Send-Pointer 514 241 240
            $app.Refresh()
            if($app.MainWindowTitle -ne $line){throw "Hover failed $line -> $($app.MainWindowTitle)"}
            $hovered=$true
            Send-Pointer 512 1 1
        }
        if($hovered -and $line -match "^Queue/$order/8/0/0/"){break}
    }
    $samples|Write-VmUtf8 "$dir/live.txt"
    $samples
    if($samples -notcontains "Queue/$order/7/1/0/0" -or !$hovered -or $line -notmatch "^Queue/$order/8/0/0/([1-9][0-9]*)$"){throw 'Order or pause failed'}
    if([int]$Matches[1] -lt 1950 -or [int]$Matches[1] -gt 2200){throw 'Timer did not preserve elapsed time'}
}finally{$env:SLINT_SCALE_FACTOR=$oldScale;[StateInput]::Restore();if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
