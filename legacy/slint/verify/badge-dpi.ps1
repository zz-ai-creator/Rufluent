param([int[]]$Scales=@(125,150,175,200),[switch]$NativeOnly)
. "$PSScriptRoot/../tools/utf8.ps1"

$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot
$viewer=if($env:SLINT_VIEWER){$env:SLINT_VIEWER}else{"$repo/.local/bin/slint-viewer.exe"}

if(!('VmDpi' -as [type])){
    Add-Type -Path "$PSScriptRoot/dpi.cs" -ReferencedAssemblies System.Drawing.Common,System.Drawing.Primitives,System.Private.Windows.Core,System.Private.Windows.GdiPlus,System.Threading.Thread
}
function Save-BadgeClient($entry,$width,$height){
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

            Start-Sleep -Milliseconds 240
            foreach($attempt in 1..12){
                $app.Refresh()
                if($app.HasExited){throw (Read-VmUtf8 "$dir/view.log" -Raw)}
                $result=[VmDpi]::Save($app.MainWindowHandle,"$dir/native-$id.png",$false,$true)
                if($result -ne 'pending'){break}
                Start-Sleep -Milliseconds 90
            }
            if($result -notlike "*Width=$([int]($width*$percent/100)), Height=$([int]($height*$percent/100))*"){throw "DPI $percent $id $result"}
        }finally{
            if(!$app.HasExited){$app.Kill();$app.WaitForExit()}
        }
 }
$previous=$env:SLINT_SCALE_FACTOR
$timer=[Diagnostics.Stopwatch]::StartNew()
Push-Location $repo
try {
 foreach($percent in $Scales){
    if($percent -notin 125,150,175,200){throw 'Unsupported scale'}
    $dir=New-Item "$repo/.local/badge-dpi/$percent" -ItemType Directory -Force
    if(!$NativeOnly){
        node reference/badges.cjs $percent
        if($LASTEXITCODE){throw "Browser reference failed at $percent"}
    }
    $env:SLINT_SCALE_FACTOR=($percent/100).ToString([cultureinfo]::InvariantCulture)
    foreach($dark in 0,1){foreach($shape in 'circular','rounded','square'){foreach($away in 0,1){
        $id="$dark-$shape-$away"
        $json=".local/badge-dpi/$percent/state.json"
        @{dark=[bool]$dark;shape=$shape;'away-mode'=[bool]$away}|ConvertTo-Json|Write-VmUtf8 $json
        Save-BadgeClient gallery/only-badges.slint 896 752
    }}}
    "Captured $percent%"
 }
 python reference/badge-dpi.py @Scales
 if($LASTEXITCODE){throw 'Badge DPI comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$previous;Pop-Location}
