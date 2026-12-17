param([switch]$Native,[switch]$Viewer)
if($Native -and $Viewer){throw 'Choose one backend'}
$useNative=!$Viewer
$ErrorActionPreference='Stop'
$oldBackground=$env:RUFLUENT_BACKGROUND_TEST
Push-Location (Split-Path $PSScriptRoot)
try {
    $mode=if($useNative){'native'}else{'viewer'}
    if($useNative){
        $env:RUFLUENT_BACKGROUND_TEST='1'
        python -I tools/windows-lcd.py
        if($LASTEXITCODE){throw 'Backend preparation failed'}
        cargo build --locked --features slint/accessibility --bin toggle-uia --manifest-path verify/text-lcd/Cargo.toml --target-dir .local/text-cargo
        if($LASTEXITCODE){throw 'Native build failed'}
    }
    foreach($page in 'checkbox','switch'){
        if($useNative){
            $exe=(Resolve-Path .local/text-cargo/debug/toggle-uia.exe).Path
            $arguments=$page
        }else{
            $exe=if($env:SLINT_VIEWER){$env:SLINT_VIEWER}else{(Resolve-Path .local/bin/slint-viewer.exe).Path}
            $arguments="--edition 1.19 --style fluent --backend winit-skia-software gallery/only-$page.slint"
        }
        $p=Start-Process $exe -ArgumentList $arguments -WindowStyle Hidden -PassThru
        try {
            foreach($i in 1..50){
                Start-Sleep -Milliseconds 100
                $p.Refresh()
                if($p.MainWindowHandle){break}
            }
            if(!$p.MainWindowHandle){throw 'Viewer window not found'}
            Start-Sleep -Milliseconds 850
            $p.Refresh()
            python -I reference/toggle-uia.py $p.MainWindowHandle $p.Id $page $mode
            if($LASTEXITCODE){throw 'Windows toggle states failed'}
        }finally{if(!$p.HasExited){$p.Kill();$p.WaitForExit()}}
    }
}finally{
    $env:RUFLUENT_BACKGROUND_TEST=$oldBackground
    Pop-Location
}
