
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
    node reference/radio.cjs
    if($LASTEXITCODE){throw 'React Radio failed'}
    $dir="$repo/.local/radio"
    foreach($dark in 0,1){
        $id=[guid]::NewGuid().ToString('N')
        $app=Start-Process node -WindowStyle Hidden -WorkingDirectory $repo -ArgumentList "reference/radio-input.cjs $dark $id" -PassThru -RedirectStandardError "$dir/input-$dark.log"
        try{
            foreach($frame in 'rest','focus','unchecked-hover','unchecked-pressed','checked-hover','checked-pressed'){
                $marker="$dir/$id-$frame"
                $deadline=[datetime]::UtcNow.AddSeconds(10)
                while(!(Test-Path $marker)){
                    if($app.HasExited -or [datetime]::UtcNow -gt $deadline){throw "Missing $frame, see $dir/input-$dark.log"}
                    Start-Sleep -Milliseconds 20
                }
                $expected=Read-VmUtf8 $marker -Raw
                $app.Refresh()
                if($app.MainWindowTitle -ne $expected){throw "Expected $expected observed $($app.MainWindowTitle)"}
                $prefix=if($frame -eq 'rest'){''}else{"$frame-"}
                $status=[VmDpi]::Save($app.MainWindowHandle,"$dir/${prefix}native-$dark.png",$false,$true,$true)
                if($status -eq 'pending'){throw "Pending $frame"}
                Remove-Item -LiteralPath $marker
            }
            if(!$app.WaitForExit(6000) -or $app.ExitCode){throw "Radio replay failed"}
        }finally{if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
    }
    python reference/radio-compare.py
    if($LASTEXITCODE){throw 'Radio comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
