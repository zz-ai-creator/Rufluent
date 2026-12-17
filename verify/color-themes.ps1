param([switch]$Replay,[int]$Only=-1)
. "$PSScriptRoot/../tools/utf8.ps1"

$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot
if(!('VmDpi' -as [type])){
    Add-Type -Path "$PSScriptRoot/dpi.cs" -ReferencedAssemblies System.Drawing.Common,System.Drawing.Primitives,System.Private.Windows.Core,System.Private.Windows.GdiPlus,System.Threading.Thread
}
function Wait-ColorFrame($name){
    $line=$app.StandardOutput.ReadLineAsync()
    if(!$line.Wait(5000)){throw "Timeout $id $name"}
    if($line.Result -ne $name){throw "Expected $id $name got $($line.Result)"}
}
function Save-ColorStates {
    $info=[Diagnostics.ProcessStartInfo]::new('node',"reference/color-theme-input.cjs $id")
    $info.WorkingDirectory=$repo
    $info.UseShellExecute=$false
    $info.CreateNoWindow=$true
    $info.RedirectStandardInput=$true
    $info.StandardInputEncoding=[Text.UTF8Encoding]::new($false,$true)
    $info.StandardOutputEncoding=[Text.UTF8Encoding]::new($false,$true)
    $info.RedirectStandardOutput=$true
    $app=[Diagnostics.Process]::Start($info)
    try{
        Wait-ColorFrame 'ready'
        $app.Refresh()
        $h=$app.MainWindowHandle
        if(!$h){throw "No color window $id"}
        [VmDpi]::AvoidHover($h)
        Start-Sleep -Milliseconds 60
        foreach($name in "base","final","tabbed","clicked","drag"){
            $app.StandardInput.WriteLine($name)
            Wait-ColorFrame $name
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

$dir="$repo/.local/color-themes"
if(!$Replay){
    node "$repo/reference/color-area.cjs" --themes
    if($LASTEXITCODE){throw 'React capture failed'}
}
$timer=[Diagnostics.Stopwatch]::StartNew()
foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw | ConvertFrom-Json)){
    $id=$case.id
    if($Only -ge 0 -and $Only -ne $id){continue}
    if($timer.Elapsed.TotalSeconds -gt 210){throw 'Color round timeout'}
    Save-ColorStates
}
if($Only -lt 0){
    python -I "$repo/reference/color-area.py" --themes
    if($LASTEXITCODE){throw 'Color comparison failed'}
}
