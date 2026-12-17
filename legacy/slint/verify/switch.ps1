param([switch]$Replay)

. "$PSScriptRoot/../tools/utf8.ps1"
$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot
$old=@{}
foreach($key in 'SLINT_SCALE_FACTOR','SLINT_BACKEND','RUFLUENT_BACKGROUND_TEST','RUFLUENT_SNAPSHOT_TEXT'){
    $old[$key]=[Environment]::GetEnvironmentVariable($key)
}
try {
    Push-Location $repo
    $env:SLINT_SCALE_FACTOR=$null
    if(!$Replay){
        node reference/switch.cjs
        if($LASTEXITCODE){throw 'Switch reference failed'}
    }
    $env:RUFLUENT_BACKGROUND_TEST='1'
    $env:SLINT_BACKEND='winit-skia-software'
    $env:RUFLUENT_SNAPSHOT_TEXT='rgb'
    python -I tools/windows-lcd.py
    if($LASTEXITCODE){throw 'Backend preparation failed'}
    cargo build --locked --features tabs-uia --bin switch-uia --manifest-path verify/text-lcd/Cargo.toml --target-dir .local/text-cargo
    if($LASTEXITCODE){throw 'Switch build failed'}
    $env:SLINT_SCALE_FACTOR='1'
    & .local/text-cargo/debug/switch-uia.exe --snapshots
    if($LASTEXITCODE){throw 'Switch render failed'}
    node reference/switch-events.cjs
    if($LASTEXITCODE){throw 'Switch event and form comparison failed'}
    node reference/switch-input.cjs
    if($LASTEXITCODE){throw 'Switch input failed'}
    python -I reference/switch.py
    if($LASTEXITCODE){throw 'Switch comparison failed'}
}finally{
    foreach($key in $old.Keys){[Environment]::SetEnvironmentVariable($key,$old[$key])}
    Pop-Location
}
