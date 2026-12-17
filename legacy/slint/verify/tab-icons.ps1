param([switch]$NativeOnly,[int[]]$Cases=(0..23))
. "$PSScriptRoot/../tools/utf8.ps1"

$ErrorActionPreference='Stop'
$FocusOnly=$true
. "$PSScriptRoot/window-input.ps1"
if(!('VmDpi' -as [type])){
    Add-Type -Path "$PSScriptRoot/dpi.cs" -ReferencedAssemblies System.Drawing.Common,System.Drawing.Primitives,System.Private.Windows.Core,System.Private.Windows.GdiPlus,System.Threading.Thread
}
$repo=Split-Path $PSScriptRoot
$old=$env:SLINT_SCALE_FACTOR
try{
    Push-Location $repo
    $env:SLINT_SCALE_FACTOR='1'
    if(!$NativeOnly){node reference/tab-icons.cjs
    if($LASTEXITCODE){throw 'React Tab failed'}}
    $dir="$repo/.local/tab-icons"
    foreach($n in $Cases){
        $id=[guid]::NewGuid().ToString('N')
        $app=Start-Process node -WindowStyle Hidden -WorkingDirectory $repo -ArgumentList "reference/tab-icons-input.cjs $n $id" -PassThru -RedirectStandardError "$dir/input-$n.log"
        try{
            foreach($frame in 'base','hover0','press0','hover6','press6','hover10','press10','hover14','press14','moving','selected'){
                $marker="$dir/$id-$frame"
                $deadline=[datetime]::UtcNow.AddSeconds(10)
                while(!(Test-Path $marker)){
                    if($app.HasExited -or [datetime]::UtcNow -gt $deadline){throw "Missing $frame, see $dir/input-$n.log"}
                    Start-Sleep -Milliseconds 20
                }
                $expected=Read-VmUtf8 $marker -Raw
                $app.Refresh()
                if($app.MainWindowTitle -ne $expected){throw "Expected $expected observed $($app.MainWindowTitle)"}
                $status=[VmDpi]::Save($app.MainWindowHandle,"$dir/native-$n-$frame.png",$false,$true,$true)
                if($status -eq 'pending'){throw "Pending $frame"}
                Remove-Item -LiteralPath $marker
            }
            if(!$app.WaitForExit(6000) -or $app.ExitCode){throw "Tab replay failed"}
        }finally{if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
    }
    python reference/tab-icons.py
    if($LASTEXITCODE){throw 'Icon comparison failed'}
    python reference/tab-motion.py
    if($LASTEXITCODE){throw 'Motion comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
