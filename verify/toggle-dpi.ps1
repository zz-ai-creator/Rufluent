param([ValidateSet(100,125,150,175,200)][int]$Percent=125,[switch]$Replay)
. "$PSScriptRoot/../tools/utf8.ps1"

$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot
if(!('VmDpi' -as [type])){
    Add-Type -Path "$PSScriptRoot/dpi.cs" -ReferencedAssemblies System.Drawing.Common,System.Drawing.Primitives,System.Private.Windows.Core,System.Private.Windows.GdiPlus,System.Threading.Thread
}
function Wait-ToggleFrame($name){
    $line=$app.StandardOutput.ReadLineAsync()
    if(!$line.Wait(5000)){throw "Timeout $id $name"}
    if($line.Result -ne $name){throw "Expected $id $name got $($line.Result)"}
}
function Save-ToggleStates {
    $info=[Diagnostics.ProcessStartInfo]::new('node',"reference/toggle-dpi-input.cjs $Percent $kind")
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
        foreach($case in $tests){
            if($case.kind -ne $kind){continue}
            $id=$case.id
            $app.StandardInput.WriteLine("$id,$($case.scheme),$([int]$case.rtl)")
            Wait-ToggleFrame "$id"
            $result=[VmDpi]::Save($h,"$dir/native-$id.png",$false,$true,$false)
            if($result -eq 'pending'){throw "No toggle frame $id"}
        }
        $app.StandardInput.Close()
        if(!$app.WaitForExit(3000) -or $app.ExitCode){throw "Node replay failed $id"}
    }finally{
        if(!$app.HasExited){$app.Kill();$app.WaitForExit()}
        $app.Dispose()
    }
}


$dir="$repo/.local/toggle-dpi-$Percent"
if(!$Replay){
    node "$repo/reference/toggle-dpi.cjs" $Percent
    if($LASTEXITCODE){throw 'React capture failed'}
}
$tests=Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json
foreach($kind in 'checkbox','switch','toggle-wrap'){Save-ToggleStates}
python -I "$repo/reference/toggle-dpi.py" $Percent
if($LASTEXITCODE){throw 'Toggle DPI comparison failed'}
