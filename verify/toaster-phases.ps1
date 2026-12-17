
. "$PSScriptRoot/../tools/utf8.ps1"
$ErrorActionPreference='Stop'
if(!('VmDpi' -as [type])){
    Add-Type -Path "$PSScriptRoot/dpi.cs" -ReferencedAssemblies System.Drawing.Common,System.Drawing.Primitives,System.Private.Windows.Core,System.Private.Windows.GdiPlus,System.Threading.Thread
}
$repo=Split-Path $PSScriptRoot
$viewer=if($env:SLINT_VIEWER){$env:SLINT_VIEWER}else{"$repo/.local/bin/slint-viewer.exe"}
$dir=New-Item -Force -Type Directory "$repo/.local/toaster-motion"
$app=Start-Process $viewer -WorkingDirectory $repo -WindowStyle Hidden -ArgumentList "--edition 1.19 --style fluent --backend winit-skia-software verify/toaster-phases.slint" -PassThru -RedirectStandardError "$dir/phases.log"
try{
    $timer=[Diagnostics.Stopwatch]::StartNew()
    do {
        Start-Sleep -Milliseconds 30
        $app.Refresh()
        if($app.HasExited){throw (Read-VmUtf8 "$dir/phases.log" -Raw)}
        $handle=[VmDpi]::Fixture($app.Id,'Phases')
        $line=[VmDpi]::Title($handle)
    }while($line -notmatch 'B-unmounted-' -and $timer.ElapsedMilliseconds -lt 5500)
    $line|Write-VmUtf8 "$dir/phases.txt"
    $line
    $times=@{}
    foreach($event in ($line -split '/'|Select-Object -Skip 1)){
        if($event -notmatch '^([ABR]-[a-z]+)-(\d+)$'){throw "Invalid event $event"}
        if($times.ContainsKey($Matches[1])){throw "Duplicate event $event"}
        $times[$Matches[1]]=[int]$Matches[2]
    }
    if($times.Count -ne 12){throw 'Missing phase'}
    foreach($id in 'A','R','B'){
        $from=if($id -eq 'B'){$times['A-unmounted']}else{$times["$id-queued"]}
        $enter=if($id -eq 'R'){201}else{600}
        $exit=if($id -eq 'R'){401}else{600}
        if([Math]::Abs($times["$id-visible"]-$from-$enter) -gt 130 -or
           [Math]::Abs($times["$id-dismissed"]-$times["$id-visible"]-350) -gt 70 -or
           [Math]::Abs($times["$id-unmounted"]-$times["$id-dismissed"]-$exit) -gt 70){
            throw "Unexpected timeline $id"
        }
    }
}finally{if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
