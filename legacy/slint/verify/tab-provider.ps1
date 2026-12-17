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
    node tools/provider.cjs gallery/only-tab-provider.slint.in --check
    if($LASTEXITCODE){throw 'Stale provider'}
    if(!$NativeOnly){node reference/tabs.cjs
    if($LASTEXITCODE){throw 'React Tab failed'}}
    $dir="$repo/.local/tabs"
    foreach($page in 'tab-provider','tabs'){
    foreach($n in $Cases){
        foreach($attempt in 1..3){
        $id=[guid]::NewGuid().ToString('N')
        $app=Start-Process node -WindowStyle Hidden -WorkingDirectory $repo -ArgumentList "reference/tab-provider-input.cjs $n $id $page" -PassThru -RedirectStandardError "$dir/input-$n.log"
        try{
            foreach($frame in 'base','final','clicked'){
                $marker="$dir/$id-$frame"
                $deadline=[datetime]::UtcNow.AddSeconds(10)
                while(!(Test-Path $marker)){
                    if($app.HasExited -or [datetime]::UtcNow -gt $deadline){throw "Missing $frame, see $dir/input-$n.log"}
                    Start-Sleep -Milliseconds 20
                }
                $expected=Read-VmUtf8 $marker -Raw
                $app.Refresh()
                if($app.MainWindowTitle -ne $expected){throw "Expected $expected observed $($app.MainWindowTitle)"}
                $status=[VmDpi]::Save($app.MainWindowHandle,"$dir/$page-$n-$frame.png",$false,$true,$true)
                if($status -eq 'pending'){throw "Pending $frame"}
                Remove-Item -LiteralPath $marker
            }
            if(!$app.WaitForExit(6000) -or $app.ExitCode){throw "Tab replay failed"}
            break
        }catch{
            if($attempt -eq 3 -or !(Select-String -Path "$dir/input-$n.log" -Pattern 'focus row (before|after) capture' -Quiet)){throw}
            Write-Warning "Window focus lost, replaying $page $n"
        }finally{if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
        }
    }
    }
    python reference/tab-provider.py
    if($LASTEXITCODE){throw 'Tab comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}