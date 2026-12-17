param([switch]$Replay,[switch]$States,[int]$Only=-1)
. "$PSScriptRoot/../tools/utf8.ps1"

$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot
$viewer=if($env:SLINT_VIEWER){$env:SLINT_VIEWER}else{"$repo/.local/bin/slint-viewer.exe"}
if(!('VmDpi' -as [type])){
    Add-Type -Path "$PSScriptRoot/dpi.cs" -ReferencedAssemblies System.Drawing.Common,System.Drawing.Primitives,System.Private.Windows.Core,System.Private.Windows.GdiPlus,System.Threading.Thread
}
function Wait-StackFrame($name){
    $line=$app.StandardOutput.ReadLineAsync()
    if(!$line.Wait(5000)){throw "Timeout $id $name"}
    if($line.Result -ne $name){throw "Expected $id $name got $($line.Result)"}
}
function Save-StackStates {
    $info=[Diagnostics.ProcessStartInfo]::new('node',"reference/toolbar-state-input.cjs $id")
    $info.WorkingDirectory=$repo
    $info.UseShellExecute=$false
    $info.CreateNoWindow=$true
    $info.RedirectStandardInput=$true
    $info.StandardInputEncoding=[Text.UTF8Encoding]::new($false,$true)
    $info.StandardOutputEncoding=[Text.UTF8Encoding]::new($false,$true)
    $info.RedirectStandardOutput=$true
    $app=[Diagnostics.Process]::Start($info)
    try{
        Wait-StackFrame 'ready'
        $app.Refresh()
        $h=$app.MainWindowHandle
        if(!$h){throw "No toolbar window $id"}
        [VmDpi]::AvoidHover($h)
        Start-Sleep -Milliseconds 60
        foreach($step in $case.states){
            $app.StandardInput.WriteLine($step.name)
            Wait-StackFrame $step.name
            $result=[VmDpi]::Save($h,"$dir/native-$id-$($step.name).png",$false,$true,$true)
            if($result -eq 'pending'){throw "No state frame $id $($step.name)"}
        }
        $app.StandardInput.Close()
        if(!$app.WaitForExit(3000) -or $app.ExitCode){throw "Node replay failed $id"}
    }finally{
        if(!$app.HasExited){$app.Kill();$app.WaitForExit()}
        $app.Dispose()
    }
}
function Save-DpiClient($entry,$width,$height,$gallery){
        if($timer.Elapsed.TotalSeconds -gt 225){throw 'DPI round timeout'}
        $app=Start-Process $viewer -WindowStyle Hidden -WorkingDirectory $repo -ArgumentList "--edition 1.19 --style fluent --backend winit-skia-software --load-data $json $entry" -PassThru -RedirectStandardError "$dir/view.log"
        try{
            foreach($n in 1..70){
                Start-Sleep -Milliseconds 40
                $app.Refresh()
                if($app.HasExited){throw (Read-VmUtf8 "$dir/view.log" -Raw)}
                if($app.MainWindowHandle){break}
            }
            if(!$app.MainWindowHandle){throw 'No viewer client'}
            [VmDpi]::AvoidHover($app.MainWindowHandle)
            Start-Sleep -Milliseconds 240
            foreach($attempt in 1..12){
                $app.Refresh()
                if($app.HasExited){throw (Read-VmUtf8 "$dir/view.log" -Raw)}
                $result=[VmDpi]::Save($app.MainWindowHandle,"$dir/native-$id.png",$gallery,$true)
                if($result -ne 'pending'){
                    # A new Skia client can still be a solid white frame at first paint.
                    $frame=[Drawing.Bitmap]::new("$dir/native-$id.png")
                    try{
                        $bg=$frame.GetPixel(0,0).ToArgb()
                        $ready=$false
                        $y=[int](112*$percent/100)
                        for($x=0;$x -lt $frame.Width;$x+=2){
                            if($frame.GetPixel($x,$y).ToArgb() -ne $bg){$ready=$true;break}
                        }
                    }finally{$frame.Dispose()}
                    if($ready){break}
                    $result='pending'
                }
                Start-Sleep -Milliseconds 90
            }
            if($result -notlike "*Width=$([int]($width*$percent/100)), Height=$([int]($height*$percent/100))*"){throw "DPI $percent $id $result"}
        }finally{
            if(!$app.HasExited){$app.Kill();$app.WaitForExit()}
        }
 }
$timer=[Diagnostics.Stopwatch]::StartNew()
$old=$env:SLINT_SCALE_FACTOR
try {
    Push-Location $repo
    $env:SLINT_SCALE_FACTOR='1'
    if(!$Replay){
        if($States){node reference/toolbar-stack.cjs --states}else{node reference/toolbar-stack.cjs}
        if($LASTEXITCODE){throw 'Toolbar reference failed'}
    }
    $dir="$repo/.local/toolbar-stack"
    $list=if($States){'states'}else{'tests'}
    $timer.Restart()
    foreach($case in (Read-VmUtf8 "$dir/$list.json" -Raw|ConvertFrom-Json)){
        if($Only -ge 0 -and $case.id -ne $Only){continue}
        $env:SLINT_SCALE_FACTOR=$case.dpi.ToString([cultureinfo]::InvariantCulture)
        $case|Select-Object scheme,rtl,scale|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
        $id=$case.id
        $percent=[int]($case.dpi*100)
        $json='.local/toolbar-stack/state.json'
        if($States){
            if($timer.Elapsed.TotalSeconds -gt 225){throw 'State timeout'}
            Save-StackStates
            continue
        }
        Save-DpiClient 'gallery/only-toolbar-radio.slint' 480 240 $false
    }
    if($Only -ge 0){return}
    if($States){python reference/toolbar-states.py}else{python reference/toolbar-stack.py}
    if($LASTEXITCODE){throw 'Toolbar stack comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
