param([switch]$Replay,[ValidateSet(100,125,150,200)][int]$Dpi=100)
$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
$old=@{}
foreach($key in 'RUFLUENT_BACKGROUND_TEST','SLINT_BACKEND','SLINT_SCALE_FACTOR'){
    $old[$key]=[Environment]::GetEnvironmentVariable($key)
}
try {
    $env:RUFLUENT_BACKGROUND_TEST='1'
    $env:SLINT_BACKEND='winit-skia-software'
    $env:SLINT_SCALE_FACTOR=($Dpi/100).ToString([Globalization.CultureInfo]::InvariantCulture)
    if(!$Replay){
        node reference/toolbar-pixels.cjs $Dpi
        if($LASTEXITCODE){throw 'React toolbar capture failed'}
    }
    python -I tools/windows-lcd.py
    if($LASTEXITCODE){throw 'Backend preparation failed'}
    cargo run --locked --bin toolbar-pixels --manifest-path verify/text-lcd/Cargo.toml --target-dir .local/text-cargo -- $Dpi
    if($LASTEXITCODE){throw 'Slint toolbar comparison failed'}
    python reference/toolbar-pixels.py $Dpi
    if($LASTEXITCODE){throw 'Toolbar pixels differ'}

}finally{
    foreach($key in $old.Keys){[Environment]::SetEnvironmentVariable($key,$old[$key])}
    Pop-Location
}
