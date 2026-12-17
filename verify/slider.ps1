param([switch]$Replay,[int]$Only=-1,[ValidateSet(100,125,150,175,200)][int]$Percent=100)
. "$PSScriptRoot/../tools/utf8.ps1"

$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot
if(!('VmDpi' -as [type])){
    Add-Type -Path "$PSScriptRoot/dpi.cs" -ReferencedAssemblies System.Drawing.Common,System.Drawing.Primitives,System.Private.Windows.Core,System.Private.Windows.GdiPlus,System.Threading.Thread
}
function Wait-SliderFrame($name){
    $line=$app.StandardOutput.ReadLineAsync()
    if(!$line.Wait(5000)){throw "Timeout $id $name"}
    if($line.Result -ne $name){throw "Expected $id $name got $($line.Result)"}
}
function Save-SliderStates {
    $info=[Diagnostics.ProcessStartInfo]::new('node',"reference/slider-input.cjs $id")
    $info.WorkingDirectory=$repo
    $info.UseShellExecute=$false
    $info.CreateNoWindow=$true
    $info.RedirectStandardInput=$true
    $info.StandardInputEncoding=[Text.UTF8Encoding]::new($false,$true)
    $info.StandardOutputEncoding=[Text.UTF8Encoding]::new($false,$true)
    $info.RedirectStandardOutput=$true
    $app=[Diagnostics.Process]::Start($info)
    try{
        Wait-SliderFrame 'ready'
        $app.Refresh()
        $h=$app.MainWindowHandle
        if(!$h){throw "No slider window $id"}
        [VmDpi]::AvoidHover($h)
        Start-Sleep -Milliseconds 60
        foreach($name in "base","focus0","focus9","press4","press11","final"){
            $app.StandardInput.WriteLine($name)
            Wait-SliderFrame $name
            $result=[VmDpi]::Save($h,"$dir/native-$id-$name.png",$false,$true,$true)
            if($result -eq 'pending'){throw "No state frame $id $name"}
        }
        $app.StandardInput.Close()
        if(!$app.WaitForExit(3000) -or $app.ExitCode){throw "Node replay failed $id"}
    }finally{
        if(!$app.HasExited){$app.Kill();$app.WaitForExit()}
        $app.Dispose()
    }
}

$old=$env:VM_SLIDER_PERCENT
try {
    $env:VM_SLIDER_PERCENT="$Percent"
    $dir="$repo/.local/slider"
    if($Percent -ne 100){$dir+="-$Percent"}
    if(!$Replay){
        node "$repo/reference/slider.cjs"
        if($LASTEXITCODE){throw 'React capture failed'}
    }
    $timer=[Diagnostics.Stopwatch]::StartNew()
    foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw | ConvertFrom-Json)){
        $id=$case.id
        if($Only -ge 0 -and $Only -ne $id){continue}
        if($timer.Elapsed.TotalSeconds -gt 210){throw 'Slider round timeout'}
        Save-SliderStates
    }
    if($Only -lt 0){
        python -I "$repo/reference/slider.py"
        if($LASTEXITCODE){throw 'Slider comparison failed'}
        node "$repo/reference/slider-proof.cjs"
        if($LASTEXITCODE){throw 'Slider proof failed'}
    }
}finally{$env:VM_SLIDER_PERCENT=$old}
