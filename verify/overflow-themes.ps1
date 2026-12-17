param([switch]$Replay,[int]$Only=-1)
. "$PSScriptRoot/../tools/utf8.ps1"

$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot
if(!('VmDpi' -as [type])){
    Add-Type -Path "$PSScriptRoot/dpi.cs" -ReferencedAssemblies System.Drawing.Common,System.Drawing.Primitives,System.Private.Windows.Core,System.Private.Windows.GdiPlus,System.Threading.Thread
}
function Wait-OverflowFrame($name){
    $line=$app.StandardOutput.ReadLineAsync()
    if(!$line.Wait(5000)){throw "Timeout $id $name"}
    if($line.Result -ne $name){throw "Expected $id $name got $($line.Result)"}
}
function Save-OverflowStates {
    $info=[Diagnostics.ProcessStartInfo]::new('node',"reference/overflow-theme-input.cjs $id")
    $info.WorkingDirectory=$repo
    $info.UseShellExecute=$false
    $info.CreateNoWindow=$true
    $info.RedirectStandardInput=$true
    $info.StandardInputEncoding=[Text.UTF8Encoding]::new($false,$true)
    $info.StandardOutputEncoding=[Text.UTF8Encoding]::new($false,$true)
    $info.RedirectStandardOutput=$true
    $app=[Diagnostics.Process]::Start($info)
    try{
        Wait-OverflowFrame 'ready'
        $app.Refresh()
        $h=$app.MainWindowHandle
        if(!$h){throw "No overflow window $id"}
        [VmDpi]::AvoidHover($h)
        Start-Sleep -Milliseconds 60
        foreach($name in "base","end","return","home","wheel","wide"){
            $app.StandardInput.WriteLine($name)
            Wait-OverflowFrame $name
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

$dir="$repo/.local/overflow-themes"
if(!$Replay){
    node "$repo/reference/overflow-long.cjs" --themes
    if($LASTEXITCODE){throw 'React capture failed'}
}
$timer=[Diagnostics.Stopwatch]::StartNew()
foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw | ConvertFrom-Json)){
    $id=$case.id
    if($Only -ge 0 -and $Only -ne $id){continue}
    if($timer.Elapsed.TotalSeconds -gt 210){throw 'Overflow round timeout'}
    Save-OverflowStates
}
if($Only -lt 0){
    python -I "$repo/reference/overflow-long.py" --themes
    if($LASTEXITCODE){throw 'Overflow comparison failed'}
}
