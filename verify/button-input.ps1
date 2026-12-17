param([switch]$Cycle,[ValidateSet(100,125,150)][int]$DpiPercent=100,[switch]$Replay,[ValidateSet('text-lcd','text-control')]$RenderProfile='text-lcd')
$ErrorActionPreference='Stop'
$old=@{}
foreach($key in 'SLINT_SCALE_FACTOR','RUFLUENT_BACKGROUND_TEST','RUFLUENT_LCD','SLINT_BACKEND','SLINT_STYLE'){
    $old[$key]=[Environment]::GetEnvironmentVariable($key)
}
Push-Location (Split-Path $PSScriptRoot)
try{
    $suite='button-input'
    if($Cycle -and $DpiPercent -ne 100){throw 'Cycle starts at 100%'}
    $flags=@(if($Cycle){'--cycle'})
    if(!$Replay){
        node reference/button-input.cjs $DpiPercent @flags
        if($LASTEXITCODE){throw 'React input baseline failed'}
    }
    $env:RUFLUENT_BACKGROUND_TEST='1'
    $env:RUFLUENT_LCD=if($RenderProfile -eq 'text-lcd'){'rgb'}else{'off'}
    $env:SLINT_BACKEND='winit-skia-software'
    $env:SLINT_STYLE='fluent'
    # Slint's proc macro otherwise bakes a constant scale into the binary.
    $env:SLINT_SCALE_FACTOR=$null
    python -I tools/windows-lcd.py
    if($LASTEXITCODE){throw 'Backend preparation failed'}
    cargo build --locked --manifest-path verify/text-lcd/Cargo.toml --target-dir .local/text-cargo --bin button-input-lcd
    if($LASTEXITCODE){throw 'Button input build failed'}
    & "$PSScriptRoot/native-replay.ps1" -Suite $suite -Cycle:$Cycle -DpiPercent $DpiPercent -RenderProfile $RenderProfile
}finally{
    foreach($key in $old.Keys){[Environment]::SetEnvironmentVariable($key,$old[$key])}
    Pop-Location
}
