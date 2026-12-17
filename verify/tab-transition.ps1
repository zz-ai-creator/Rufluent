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
        node reference/tab-transition.cjs
        if($LASTEXITCODE){throw 'React transition capture failed'}
    }
    python -I tools/windows-lcd.py
    if($LASTEXITCODE){throw 'Backend preparation failed'}
    cargo run --locked --features tab-transition --bin tab-transition --manifest-path verify/text-lcd/Cargo.toml --target-dir .local/text-cargo
    if($LASTEXITCODE){throw 'Slint transition comparison failed'}
    python reference/tab-transition.py
    if($LASTEXITCODE){throw 'Indicator pixels differ'}

}finally{
    foreach($key in $old.Keys){[Environment]::SetEnvironmentVariable($key,$old[$key])}
    Pop-Location
}
