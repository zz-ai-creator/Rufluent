param([switch]$Replay,[switch]$Windows)
$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
try {
    node tools/provider.cjs gallery/only-identity.slint.in --check
    if($LASTEXITCODE){throw 'Stale identity example'}
    if(!$Replay){
        node reference/rendering.cjs
        if($LASTEXITCODE){throw 'Identity reference failed'}
    }
    node reference/identity-input.cjs
    if($LASTEXITCODE){throw 'Identity replay failed'}
    if($Windows){
        $exe=if($env:SLINT_VIEWER){$env:SLINT_VIEWER}else{(Resolve-Path .local/bin/slint-viewer.exe).Path}
        $p=Start-Process $exe -ArgumentList '--edition 1.19 --style fluent --backend winit-skia-software gallery/only-identity.slint' -WindowStyle Hidden -PassThru
        try {
            foreach($i in 1..50){
                Start-Sleep -Milliseconds 100
                $p.Refresh()
                if($p.MainWindowHandle){break}
            }
            if(!$p.MainWindowHandle){throw 'Viewer window not found'}
            Start-Sleep -Milliseconds 850
            $p.Refresh()
            python -I reference/identity-windows.py $p.MainWindowHandle $p.Id
            if($LASTEXITCODE){throw 'Windows automation IDs failed'}
        }finally{if(!$p.HasExited){$p.Kill()}}
    }
}finally{Pop-Location}
