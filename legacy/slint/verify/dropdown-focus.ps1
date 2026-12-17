param([switch]$Editable,[ValidateSet(100,125,150)][int]$DpiPercent=100,[switch]$Replay,[ValidateSet('text-lcd','text-control')]$RenderProfile='text-lcd')
$ErrorActionPreference='Stop'
$old=@{}
foreach($key in 'SLINT_SCALE_FACTOR','RUFLUENT_BACKGROUND_TEST','RUFLUENT_LCD','SLINT_BACKEND','SLINT_STYLE'){
    $old[$key]=[Environment]::GetEnvironmentVariable($key)
}
Push-Location (Split-Path $PSScriptRoot)
try{
    $suite=if($Editable){'combobox-focus'}else{'dropdown-focus'}
    if(!$Replay){
        node reference/dropdown-focus.cjs $DpiPercent $suite
        if($LASTEXITCODE){throw 'React focus baseline failed'}
    }
    $env:RUFLUENT_BACKGROUND_TEST='1'
    $env:RUFLUENT_LCD=if($RenderProfile -eq 'text-lcd'){'rgb'}else{'off'}
    $env:SLINT_BACKEND='winit-skia-software'
    $env:SLINT_STYLE='fluent'
    $env:SLINT_SCALE_FACTOR=$null
    python -I tools/windows-lcd.py
    if($LASTEXITCODE){throw 'Backend preparation failed'}
    cargo build --locked --manifest-path verify/text-lcd/Cargo.toml --target-dir .local/text-cargo --bin dropdown-focus-lcd
    if($LASTEXITCODE){throw 'Dropdown focus build failed'}
    & "$PSScriptRoot/native-replay.ps1" -Suite $suite -DpiPercent $DpiPercent -RenderProfile $RenderProfile
}finally{
    foreach($key in $old.Keys){[Environment]::SetEnvironmentVariable($key,$old[$key])}
    Pop-Location
}
