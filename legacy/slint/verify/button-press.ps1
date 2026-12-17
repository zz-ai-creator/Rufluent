param([switch]$Replay,[ValidateSet(100,125,150)][int]$DpiPercent=100,[ValidateSet('small','medium','large')][string]$Size='medium',[ValidateSet('text-lcd','text-control')]$RenderProfile='text-lcd')
$ErrorActionPreference='Stop'
$old=@{}
foreach($key in 'SLINT_SCALE_FACTOR','RUFLUENT_BACKGROUND_TEST','RUFLUENT_LCD','SLINT_BACKEND','SLINT_STYLE'){
    $old[$key]=[Environment]::GetEnvironmentVariable($key)
}
Push-Location (Split-Path $PSScriptRoot)
try{
    $suite='button-press'
    if(!$Replay){
        node reference/button-press.cjs $Size $DpiPercent
        if($LASTEXITCODE){throw 'React press baseline failed'}
    }
    $env:RUFLUENT_BACKGROUND_TEST='1'
    $env:RUFLUENT_LCD=if($RenderProfile -eq 'text-lcd'){'rgb'}else{'off'}
    $env:SLINT_BACKEND='winit-skia-software'
    $env:SLINT_STYLE='fluent'
    $env:SLINT_SCALE_FACTOR=($DpiPercent/100.0).ToString([cultureinfo]::InvariantCulture)
    python -I tools/windows-lcd.py
    if($LASTEXITCODE){throw 'Backend preparation failed'}
    cargo build --locked --manifest-path verify/text-lcd/Cargo.toml --target-dir .local/text-cargo --bin button-focus-lcd
    if($LASTEXITCODE){throw 'Button focus build failed'}
    & "$PSScriptRoot/native-replay.ps1" -Suite $suite -DpiPercent $DpiPercent -ButtonSize $Size -RenderProfile $RenderProfile
}finally{
    foreach($key in $old.Keys){[Environment]::SetEnvironmentVariable($key,$old[$key])}
    Pop-Location
}
