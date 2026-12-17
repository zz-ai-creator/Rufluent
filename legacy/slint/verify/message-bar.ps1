param([switch]$Provider,[switch]$Replay,[ValidateSet('text-lcd','text-control','viewer')]$RenderProfile='text-lcd')
. "$PSScriptRoot/../tools/utf8.ps1"

$ErrorActionPreference='Stop'
$FocusOnly=$true
. "$PSScriptRoot/window-input.ps1"
if(!('VmDpi' -as [type])){
    Add-Type -Path "$PSScriptRoot/dpi.cs" -ReferencedAssemblies System.Drawing.Common,System.Drawing.Primitives,System.Private.Windows.Core,System.Private.Windows.GdiPlus,System.Threading.Thread
}
$repo=Split-Path $PSScriptRoot
$old=@{}
foreach($key in 'SLINT_SCALE_FACTOR','RUFLUENT_BACKGROUND_TEST','RUFLUENT_LCD','SLINT_BACKEND','SLINT_STYLE'){
    $old[$key]=[Environment]::GetEnvironmentVariable($key)
}
try{
    Push-Location $repo
    $env:SLINT_SCALE_FACTOR='1'
    $flag=if($Provider){'--provider'}else{'--standard'}
    $mode=if($Provider){'provider'}else{'standard'}
    if($Provider){
        node tools/provider.cjs gallery/only-message-provider.slint.in --check
        if($LASTEXITCODE){throw 'Stale template'}
    }
    if(!$Replay){
        node reference/message-bar.cjs $flag
        if($LASTEXITCODE){throw 'React Message failed'}
    }
    if($RenderProfile -ne 'viewer'){
        $env:RUFLUENT_BACKGROUND_TEST='1'
        $env:RUFLUENT_LCD=if($RenderProfile -eq 'text-lcd'){'rgb'}else{'off'}
        $env:SLINT_BACKEND='winit-skia-software'
        $env:SLINT_STYLE='fluent'
        python -I tools/windows-lcd.py
        if($LASTEXITCODE){throw 'Backend preparation failed'}
        cargo build --locked --manifest-path verify/text-lcd/Cargo.toml --target-dir .local/text-cargo --bin message-lcd
        if($LASTEXITCODE){throw 'Message build failed'}
        $suite=if($Provider){'message-provider'}else{'message-bar'}
        & "$PSScriptRoot/native-replay.ps1" -Suite $suite -RenderProfile $RenderProfile
        return
    }
    $dir="$repo/.local/message-bar"
    if($Provider){$dir="$repo/.local/message-provider"}
    foreach($dark in 0..3){
        $id=[guid]::NewGuid().ToString('N')
        $app=Start-Process node -WindowStyle Hidden -WorkingDirectory $repo -ArgumentList "reference/message-bar-input.cjs $dark $id $mode" -PassThru -RedirectStandardError "$dir/input-$dark.log"
        try{
            foreach($frame in 'base','focus'){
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
            if(!$app.WaitForExit(6000) -or $app.ExitCode){throw "Message replay failed"}
        }finally{if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
    }
    if($Provider){
        $viewer=if($env:SLINT_VIEWER){$env:SLINT_VIEWER}else{'.local/bin/slint-viewer.exe'}
        foreach($i in 4..17){
            @{scheme=[Math]::Floor($i/2);rtl=[bool]($i%2)}|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
            & $viewer --edition 1.19 --style fluent --backend winit-skia-software --load-data "$dir/state.json" --screenshot "$dir/native-$i-base.png" gallery/only-message-provider.slint
            if($LASTEXITCODE){throw 'Render failed'}
        }
    }
    python reference/message-bar.py $flag
    if($LASTEXITCODE){throw 'Message comparison failed'}
}finally{
    foreach($key in $old.Keys){[Environment]::SetEnvironmentVariable($key,$old[$key])}
    Pop-Location
}
