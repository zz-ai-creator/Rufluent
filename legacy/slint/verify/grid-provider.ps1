param([switch]$Replay)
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
    node tools/provider.cjs gallery/only-grid-provider.slint.in --check
    if($LASTEXITCODE){throw 'Stale grid template'}
    node reference/grid-identity.cjs
    if($LASTEXITCODE){throw "Identity transitions failed"}
    if(!$Replay){
        node reference/grid-provider.cjs
        if($LASTEXITCODE){throw 'React Grid failed'}
    }
    $dir="$repo/.local/grid-provider"
    foreach($dark in 0..3){
        $id=[guid]::NewGuid().ToString('N')
        $app=Start-Process node -WindowStyle Hidden -WorkingDirectory $repo -ArgumentList "reference/grid-provider-input.cjs $dark $id" -PassThru -RedirectStandardError "$dir/input-$dark.log"
        try{
            foreach($frame in 0..7){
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
            if(!$app.WaitForExit(6000) -or $app.ExitCode){throw "Grid replay failed"}
        }finally{if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
    }
    $viewer=if($env:SLINT_VIEWER){$env:SLINT_VIEWER}else{"$repo/.local/bin/slint-viewer.exe"}
    foreach($i in 4..17){
        @{scheme=[Math]::Floor($i/2);rtl=[bool]($i%2)}|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
        & $viewer --edition 1.19 --style fluent --backend winit-skia-software --load-data "$dir/state.json" --screenshot "$dir/native-$i-0.png" gallery/only-grid-provider.slint
        if($LASTEXITCODE){throw 'Render failed'}
    }
    python reference/grid-provider.py
    if($LASTEXITCODE){throw 'Grid comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
