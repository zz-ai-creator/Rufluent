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
        node reference/table-uia.cjs
        if($LASTEXITCODE){throw 'React accessibility capture failed'}
        node reference/table-selection-uia.cjs
        if($LASTEXITCODE){throw 'React selection capture failed'}
    }
    python -I tools/windows-lcd.py
    if($LASTEXITCODE){throw 'Backend preparation failed'}
    cargo build --locked --features slint/accessibility --bin table-uia --manifest-path verify/text-lcd/Cargo.toml --target-dir .local/text-cargo
    if($LASTEXITCODE){throw 'Native build failed'}
    python -I reference/table-uia.py
    if($LASTEXITCODE){throw 'Table accessibility comparison failed'}
}finally{
    foreach($key in $old.Keys){[Environment]::SetEnvironmentVariable($key,$old[$key])}
    Pop-Location
}
