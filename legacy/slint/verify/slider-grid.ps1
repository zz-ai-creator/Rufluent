$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
$old=$env:RUFLUENT_BACKGROUND_TEST
try {
    $env:RUFLUENT_BACKGROUND_TEST='1'
    python -I tools/windows-lcd.py
    if($LASTEXITCODE){throw 'Backend preparation failed'}
    cargo build --locked --manifest-path verify/text-lcd/Cargo.toml --target-dir .local/text-cargo --bin slider-grid
    if($LASTEXITCODE){throw 'Slider grid build failed'}
    node reference/slider-form.cjs --native
    if($LASTEXITCODE){throw 'Slider form or grid comparison failed'}
}finally{
    $env:RUFLUENT_BACKGROUND_TEST=$old
    Pop-Location
}
