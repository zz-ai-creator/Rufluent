param([switch]$Replay,[switch]$Checkbox)
$kind=if($Checkbox){'checkbox'}else{'switch'}
$flags=@(if($Checkbox){'--checkbox'})
$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
$old=@{}
foreach($key in 'RUFLUENT_BACKGROUND_TEST','SLINT_BACKEND','SLINT_SCALE_FACTOR','RUFLUENT_SNAPSHOT_TEXT'){
    $old[$key]=[Environment]::GetEnvironmentVariable($key)
}
try {
    $env:RUFLUENT_BACKGROUND_TEST='1'
    $env:SLINT_BACKEND='winit-skia-software'
    $env:SLINT_SCALE_FACTOR=$null
    if(!$Replay){
        node reference/switch-uia.cjs @flags
        if($LASTEXITCODE){throw 'React accessibility capture failed'}
    }
    $wrapFlags=@(if(!$Checkbox){'--switch'})
    if(!$Replay){
        node reference/checkbox-wrap.cjs @wrapFlags
        if($LASTEXITCODE){throw "$kind wrapped label reference failed"}
    }
    node reference/checkbox-wrap-input.cjs @wrapFlags
    if($LASTEXITCODE){throw "$kind wrapped label clicks failed"}
    node reference/switch-events.cjs @flags
    if($LASTEXITCODE){throw "$kind events mismatch"}
    python -I tools/windows-lcd.py
    if($LASTEXITCODE){throw 'Backend preparation failed'}
    cargo build --locked --features tabs-uia --bin "$kind-uia" --manifest-path verify/text-lcd/Cargo.toml --target-dir .local/text-cargo
    if($LASTEXITCODE){throw 'Native build failed'}
    python -I reference/switch-uia.py @flags
    if($LASTEXITCODE){throw "$kind accessibility comparison failed"}
    $env:SLINT_SCALE_FACTOR='1'
    $env:RUFLUENT_SNAPSHOT_TEXT='rgb'
    $captions=@(Get-Content -Encoding UTF8 -Raw ".local/$kind-wrap/actions.json" | ConvertFrom-Json | ForEach-Object {if(!$_.rtl){$_.scheme; $_.lang; $_.label}})
    & ".local/text-cargo/debug/$kind-uia.exe" --wrap @captions
    if($LASTEXITCODE){throw "$kind wrapped label render failed"}
    python -I reference/checkbox-wrap.py @wrapFlags
    if($LASTEXITCODE){throw "$kind wrapped label comparison failed"}
}finally{
    foreach($key in $old.Keys){[Environment]::SetEnvironmentVariable($key,$old[$key])}
    Pop-Location
}
