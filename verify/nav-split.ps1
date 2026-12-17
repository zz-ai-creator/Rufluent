param([switch]$Dynamic,[switch]$Nested,[switch]$States,[switch]$Replay,[ValidateSet('text-lcd','text-control')]$RenderProfile='text-lcd')
$ErrorActionPreference='Stop'
$old=@{}
foreach($key in 'SLINT_SCALE_FACTOR','RUFLUENT_BACKGROUND_TEST','RUFLUENT_LCD','SLINT_BACKEND','SLINT_STYLE'){
    $old[$key]=[Environment]::GetEnvironmentVariable($key)
}
Push-Location (Split-Path $PSScriptRoot)
try{
    if(([int]$Nested.IsPresent + [int]$States.IsPresent + [int]$Dynamic.IsPresent) -gt 1){throw 'Select one split navigation suite'}
    $suite=if($Dynamic){'nav-split-dynamic'}elseif($States){'nav-split-states'}elseif($Nested){'nav-nested'}else{'nav-split'}
    $opts=@()
    if($Dynamic){$opts+='--dynamic'}
    if($States){$opts+='--states'}
    if($Nested){$opts+='--nested'}
    if(!$Replay){
        node reference/nav-split.cjs @opts
        if($LASTEXITCODE){throw 'React SplitNavItem baseline failed'}
    }
    $env:RUFLUENT_BACKGROUND_TEST='1'
    $env:RUFLUENT_LCD=if($RenderProfile -eq 'text-lcd'){'rgb'}else{'off'}
    $env:SLINT_BACKEND='winit-skia-software'
    $env:SLINT_STYLE='fluent'
    $env:SLINT_SCALE_FACTOR='1'
    python -I tools/windows-lcd.py
    if($LASTEXITCODE){throw 'Backend preparation failed'}
    cargo build --locked --manifest-path verify/text-lcd/Cargo.toml --target-dir .local/text-cargo --bin nav-split-lcd
    if($LASTEXITCODE){throw 'SplitNavItem build failed'}
    & "$PSScriptRoot/native-replay.ps1" -Suite $suite -RenderProfile $RenderProfile
}finally{
    foreach($key in $old.Keys){[Environment]::SetEnvironmentVariable($key,$old[$key])}
    Pop-Location
}
