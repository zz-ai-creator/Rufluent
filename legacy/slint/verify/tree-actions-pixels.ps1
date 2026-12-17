param([ValidateSet(100,125,150)][int[]]$DpiPercent=@(100,125,150),[switch]$Controlled)
$ErrorActionPreference='Stop'
Push-Location "$PSScriptRoot/.."
try {
    python -I tools/windows-lcd.py
    if($LASTEXITCODE){throw 'Cannot prepare native renderer'}
    cargo build --manifest-path verify/text-lcd/Cargo.toml --bin tree-actions-pixels --locked --target-dir .local/text-cargo -j 6
    if($LASTEXITCODE){throw 'Cannot compile native renderer'}
    $failed=@()
    $options=@()
    if($Controlled){$options=@('--controlled')}
    foreach($dpi in $DpiPercent){
        node reference/tree-actions-pixels.cjs $dpi @options
        if($LASTEXITCODE){throw 'React capture failed'}
        python -X utf8 reference/tree-actions-pixels.py $dpi @options
        if($LASTEXITCODE){$failed+=$dpi}
    }
    if($failed.Length){throw "Tree actions comparison failed at $failed"}
} finally { Pop-Location }
