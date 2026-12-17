[CmdletBinding()]
param([ValidateSet('checkbox','switch')][string]$Kind='checkbox',[switch]$Replay,[int]$Only=-1)
. "$PSScriptRoot/../tools/utf8.ps1"

$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot
if(!('VmDpi' -as [type])){
    Add-Type -Path "$PSScriptRoot/dpi.cs" -ReferencedAssemblies System.Drawing.Common,System.Drawing.Primitives,System.Private.Windows.Core,System.Private.Windows.GdiPlus,System.Threading.Thread
}
if(!('ToggleWindow' -as [type])){
    Add-Type 'using System; using System.Runtime.InteropServices; public static class ToggleWindow { [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow(); }'
}
function Wait-ToggleFrame($name){
    $line=$app.StandardOutput.ReadLineAsync()
    if(!$line.Wait(5000)){throw "Timeout $id $name"}
    if($line.Result -ne $name){throw "Expected $id $name got $($line.Result)"}
}
function Save-ToggleStates {
    $info=[Diagnostics.ProcessStartInfo]::new('node',"reference/toggle-state-input.cjs $kind $id")
    $info.WorkingDirectory=$repo
    $info.UseShellExecute=$false
    $info.CreateNoWindow=$true
    $info.RedirectStandardInput=$true
    $info.StandardInputEncoding=[Text.UTF8Encoding]::new($false,$true)
    $info.StandardOutputEncoding=[Text.UTF8Encoding]::new($false,$true)
    $info.RedirectStandardOutput=$true
    $app=[Diagnostics.Process]::Start($info)
    try{
        Wait-ToggleFrame 'ready'
        $app.Refresh()
        $h=$app.MainWindowHandle
        if(!$h){throw "No toggle window $id"}
        [VmDpi]::AvoidHover($h)
        Start-Sleep -Milliseconds 60
        foreach($frame in $case.frames){
            $name=$frame.name
            $app.StandardInput.WriteLine($name)
            if($name.StartsWith('focus')){Wait-ToggleFrame "focus=$($frame.index)"}
            Wait-ToggleFrame $name
            $result=[VmDpi]::Save($h,"$dir/native-$id-$name.png",$false,$true,$true)
            if($name.StartsWith('focus')){
                $foreground=[ToggleWindow]::GetForegroundWindow() -eq $h
                Write-Verbose "Case $id $name focused=$($frame.index) foreground=$foreground"
            }
            if($result -eq 'pending'){throw "No state frame $id $name"}
        }
        $app.StandardInput.Close()
        if(!$app.WaitForExit(3000) -or $app.ExitCode){throw "Node replay failed $id"}
    }finally{
        if(!$app.HasExited){$app.Kill();$app.WaitForExit()}
        $app.Dispose()
    }
}

$dir="$repo/.local/$kind-states"
if(!$Replay){
    node "$repo/reference/toggle-states.cjs" $kind
    if($LASTEXITCODE){throw 'React capture failed'}
}
$timer=[Diagnostics.Stopwatch]::StartNew()
foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw | ConvertFrom-Json)){
    $id=$case.id
    if($Only -ge 0 -and $Only -ne $id){continue}
    if($timer.Elapsed.TotalSeconds -gt 210){throw 'Toggle round timeout'}
    Save-ToggleStates
}
if($Only -lt 0){
    python -I "$repo/reference/toggle-states.py" $kind
    if($LASTEXITCODE){throw 'Toggle comparison failed'}
}
