param([switch]$Provider)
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
    $flag=if($Provider){'--provider'}else{'--standard'}
    $mode=if($Provider){'provider'}else{'standard'}
    if($Provider){
        node tools/provider.cjs gallery/only-swatch-provider.slint.in --check
        if($LASTEXITCODE){throw 'Stale template'}
    }
    node reference/swatch-model.cjs
    if($LASTEXITCODE){throw "Swatch model transitions failed"}
    node reference/swatch-grid.cjs $flag
    if($LASTEXITCODE){throw 'React Swatch failed'}
    $dir="$repo/.local/swatch-grid"
    if($Provider){$dir="$repo/.local/swatch-provider"}
    foreach($dark in 0..15){
        $id=[guid]::NewGuid().ToString('N')
        $app=Start-Process node -WindowStyle Hidden -WorkingDirectory $repo -ArgumentList "reference/swatch-grid-input.cjs $dark $id $mode" -PassThru -RedirectStandardError "$dir/input-$dark.log"
        try{
            foreach($frame in 'base','final','clicked'){
                $marker="$dir/$id-$frame"
                $deadline=[datetime]::UtcNow.AddSeconds(10)
                while(!(Test-Path $marker)){
                    if($app.HasExited -or [datetime]::UtcNow -gt $deadline){throw "Missing $frame, see $dir/input-$dark.log"}
                    Start-Sleep -Milliseconds 20
                }
                $expected=Read-VmUtf8 $marker -Raw
                $app.Refresh()
                if($app.MainWindowTitle -ne $expected){throw "Expected $expected observed $($app.MainWindowTitle)"}
                $status=[VmDpi]::Save($app.MainWindowHandle,"$dir/native-$dark-$frame.png",$false,$true,$true)
                if($status -eq 'pending'){throw "Pending $frame"}
                Remove-Item -LiteralPath $marker
            }
            if(!$app.WaitForExit(6000) -or $app.ExitCode){throw "Swatch replay failed"}
        }finally{if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
    }
    if($Provider){
        $viewer=if($env:SLINT_VIEWER){$env:SLINT_VIEWER}else{'.local/bin/slint-viewer.exe'}
        foreach($i in 16..71){
            & $viewer --edition 1.19 --style fluent --backend winit-skia-software --load-data "$dir/$i.json" --screenshot "$dir/native-$i-base.png" gallery/only-swatch-provider.slint
            if($LASTEXITCODE){throw 'Render failed'}
        }
    }
    python reference/swatch-grid.py $flag
    if($LASTEXITCODE){throw 'Swatch comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
