param([switch]$Replay)
$ErrorActionPreference='Stop'
$oldBackground=$env:RUFLUENT_BACKGROUND_TEST
Push-Location (Split-Path $PSScriptRoot)
try {
    $env:RUFLUENT_BACKGROUND_TEST='1'
    python -I tools/windows-lcd.py
    if($LASTEXITCODE){throw 'Backend preparation failed'}
    cargo build --locked --features slint/accessibility --bin tag-uia --manifest-path verify/text-lcd/Cargo.toml --target-dir .local/text-cargo
    if($LASTEXITCODE){throw 'Native build failed'}
    if(!$Replay){
        node reference/tag-access.cjs
        if($LASTEXITCODE){throw 'React accessibility capture failed'}
    }
    $exe=(Resolve-Path .local/text-cargo/debug/tag-uia.exe).Path
    foreach($mode in 'plain','selectable','plain-rtl','selectable-rtl','roles'){
        $p=Start-Process $exe -ArgumentList $mode -WindowStyle Hidden -PassThru
        try {
            foreach($i in 1..50){
                Start-Sleep -Milliseconds 100
                $p.Refresh()
                if($p.MainWindowHandle){break}
            }
            if(!$p.MainWindowHandle){throw 'Viewer window not found'}
            Start-Sleep -Milliseconds 850
            $p.Refresh()
            python -I reference/tag-uia.py $p.MainWindowHandle $p.Id $mode
            if($LASTEXITCODE){throw 'Windows tag accessibility failed'}
        }finally{if(!$p.HasExited){$p.Kill();$p.WaitForExit()}}
    }
}finally{
    $env:RUFLUENT_BACKGROUND_TEST=$oldBackground
    Pop-Location
}
