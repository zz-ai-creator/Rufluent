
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
    node reference/rating.cjs
    if($LASTEXITCODE){throw 'React Rating failed'}
    $dir="$repo/.local/rating"
    foreach($dark in 0,1){foreach($color in 'neutral','brand','marigold'){
        $id=[guid]::NewGuid().ToString('N')
        $app=Start-Process node -WindowStyle Hidden -WorkingDirectory $repo -ArgumentList "reference/rating-input.cjs $dark $id $color" -PassThru -RedirectStandardError "$dir/input-$dark.log"
        try{
            foreach($frame in 'rest','hover','keyboard'){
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
                $status=[VmDpi]::Save($app.MainWindowHandle,"$dir/${prefix}native-$dark-$color.png",$false,$true,$true)
                if($status -eq 'pending'){throw "Pending $frame"}
                Remove-Item -LiteralPath $marker
            }
            if(!$app.WaitForExit(6000) -or $app.ExitCode){throw "Rating replay failed"}
        }finally{if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
    }
    }
    Copy-Item "$dir/keyboard-native-1-marigold.png" "$dir/keyboard-native.png" -Force
    python reference/rating-compare.py
    if($LASTEXITCODE){throw 'Rating comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
