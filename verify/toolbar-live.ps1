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
    python -I tools/windows-lcd.py --toolbar-trace
    if($LASTEXITCODE){throw 'Backend preparation failed'}
    cargo build --locked --bin toolbar-live --manifest-path verify/text-lcd/Cargo.toml --target-dir .local/text-cargo
    if($LASTEXITCODE){throw 'Toolbar build failed'}
    python -I reference/toolbar-live.py
    if($LASTEXITCODE){throw 'Live toolbar check failed'}
}finally{
    try {python -I tools/windows-lcd.py}
    finally {
        foreach($key in $old.Keys){[Environment]::SetEnvironmentVariable($key,$old[$key])}
        Pop-Location
    }
}
