param([switch]$Replay,[switch]$StrictMask,[ValidateSet(100,125,150,175,200)][int]$Percent=100)
. "$PSScriptRoot/../tools/utf8.ps1"
$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
$old=@{}
foreach($key in 'RUFLUENT_STRICT_MASK','SLINT_SCALE_FACTOR','SLINT_BACKEND','RUFLUENT_LCD','RUFLUENT_BACKGROUND_TEST'){
    $old[$key]=[Environment]::GetEnvironmentVariable($key)
}
try {
    $env:RUFLUENT_STRICT_MASK=if($StrictMask){"1"}else{"0"}
    $env:SLINT_SCALE_FACTOR=($Percent/100).ToString([Globalization.CultureInfo]::InvariantCulture)
    if(!$Replay){
        node reference/radio-viewport.cjs
        if($LASTEXITCODE){throw 'React viewport failed'}
        node reference/radio-viewport.cjs --large
        if($LASTEXITCODE){throw 'React large viewport failed'}
    }
    $env:RUFLUENT_BACKGROUND_TEST='1'
    $env:SLINT_BACKEND='winit-skia-software'
    $env:RUFLUENT_LCD='1'
    python -I tools/windows-lcd.py
    if($LASTEXITCODE){throw 'Window preparation failed'}
    $scale=$env:SLINT_SCALE_FACTOR
    $env:SLINT_SCALE_FACTOR=$null
    cargo build --locked --manifest-path verify/text-lcd/Cargo.toml --target-dir .local/text-cargo --features slint/accessibility --bin radio-viewport
    if($LASTEXITCODE){throw 'Native viewport build failed'}
    $env:SLINT_SCALE_FACTOR=$scale
    & .local/text-cargo/debug/radio-viewport.exe
    if($LASTEXITCODE){throw 'Native viewport failed'}
    python reference/radio-viewport.py
    if($LASTEXITCODE){throw 'Viewport comparison failed'}
}finally{
    foreach($key in $old.Keys){[Environment]::SetEnvironmentVariable($key,$old[$key])}
    Pop-Location
}
