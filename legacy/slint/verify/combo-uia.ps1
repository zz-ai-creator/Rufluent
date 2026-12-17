param([switch]$Replay)
$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
$old=@{}
foreach($key in 'RUFLUENT_BACKGROUND_TEST','SLINT_BACKEND','SLINT_SCALE_FACTOR'){
    $old[$key]=[Environment]::GetEnvironmentVariable($key)
}
try {
    $env:RUFLUENT_BACKGROUND_TEST='1'
    $env:SLINT_BACKEND='winit-skia-software'
    $env:SLINT_SCALE_FACTOR='1'
    if(!$Replay){
        node reference/combo-uia.cjs
        if($LASTEXITCODE){throw 'React accessibility capture failed'}
    }
    python -I tools/windows-lcd.py
    if($LASTEXITCODE){throw 'Backend preparation failed'}
    cargo build --locked --features slint/accessibility --bin combo-uia --manifest-path verify/text-lcd/Cargo.toml --target-dir .local/text-cargo
    if($LASTEXITCODE){throw 'Native build failed'}
    Add-Type -Path "$PSScriptRoot/dpi.cs" -ReferencedAssemblies System.Drawing.Common,System.Drawing.Primitives,System.Private.Windows.Core,System.Private.Windows.GdiPlus,System.Threading.Thread
    foreach($page in 'fluent-dropdown','combobox','restricted'){
        foreach($direction in 'ltr','rtl'){
            $app=Start-Process '.local/text-cargo/debug/combo-uia.exe' -ArgumentList $page,$direction -WindowStyle Hidden -PassThru
            try {
                foreach($i in 1..60){
                    Start-Sleep -Milliseconds 100
                    $h=[VmDpi]::Fixture($app.Id,'')
                    if($h -ne [IntPtr]::Zero){break}
                }
                if($h -eq [IntPtr]::Zero){throw 'Combo window not found'}
                Start-Sleep -Milliseconds 400
                python -I reference/combo-uia.py $h $app.Id $page $direction
                if($LASTEXITCODE){throw 'Windows combo states failed'}
            }finally{if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
        }
    }
}finally{
    foreach($key in $old.Keys){[Environment]::SetEnvironmentVariable($key,$old[$key])}
    Pop-Location
}
