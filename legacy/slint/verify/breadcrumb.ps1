param([switch]$Provider,[switch]$Icons)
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
    if($Icons){$Provider=$true}
    $suffix=if($Icons){'-icons'}elseif($Provider){'-provider'}else{''}
    $flag=if($Icons){'--icons'}elseif($Provider){'--provider'}else{'--standard'}
    $mode=if($Icons){'icons'}elseif($Provider){'provider'}else{'standard'}
    if($Provider){
        node tools/provider.cjs "gallery/only-breadcrumb$suffix.slint.in" --check
        if($LASTEXITCODE){throw 'Stale template'}
    }
    node reference/breadcrumb.cjs $flag
    if($LASTEXITCODE){throw 'React Breadcrumb failed'}
    if($Icons){
        node reference/breadcrumb-geometry.cjs
        if($LASTEXITCODE){throw 'Breadcrumb icon geometry mismatch'}
    }
    $dir="$repo/.local/breadcrumb"
    $dir+=$suffix
    $frames=@('base','focus')
    $pointers=if($Icons){0..4}else{0,3}
    foreach($j in $pointers){$frames+=@("hover$j","down$j")}
    foreach($dark in 0..3){
        $id=[guid]::NewGuid().ToString('N')
        $app=Start-Process node -WindowStyle Hidden -WorkingDirectory $repo -ArgumentList "reference/breadcrumb-input.cjs $dark $id $mode" -PassThru -RedirectStandardError "$dir/input-$dark.log"
        try{
            foreach($frame in $frames){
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
            if(!$app.WaitForExit(6000) -or $app.ExitCode){throw "Breadcrumb replay failed"}
        }finally{if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
    }
    if($Provider){
        $viewer=if($env:SLINT_VIEWER){$env:SLINT_VIEWER}else{'.local/bin/slint-viewer.exe'}
        foreach($i in 4..17){
            @{scheme=[Math]::Floor($i/2);rtl=[bool]($i%2)}|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
            & $viewer --edition 1.19 --style fluent --backend winit-skia-software --load-data "$dir/state.json" --screenshot "$dir/native-$i-base.png" "gallery/only-breadcrumb$suffix.slint"
            if($LASTEXITCODE){throw 'Render failed'}
        }
    }
    python reference/breadcrumb.py $flag
    if($LASTEXITCODE){throw 'Breadcrumb comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
