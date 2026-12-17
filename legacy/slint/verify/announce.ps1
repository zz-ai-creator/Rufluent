param([switch]$Replay,[switch]$Windows)
$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
try {
    if(!$Replay){
        node reference/announce.cjs
        if($LASTEXITCODE){throw 'Announcer reference failed'}
    }
    node reference/announce-input.cjs
    if($LASTEXITCODE){throw 'Announcer replay failed'}
    if($Windows){
        $exe=if($env:SLINT_VIEWER){$env:SLINT_VIEWER}else{(Resolve-Path .local/bin/slint-viewer.exe).Path}
        $p=Start-Process $exe -ArgumentList '--edition 1.19 --style fluent --backend winit-skia-software gallery/only-announce.slint' -WindowStyle Hidden -PassThru
        try {
            foreach($i in 1..50){
                Start-Sleep -Milliseconds 100
                $p.Refresh()
                if($p.MainWindowHandle){break}
            }
            if(!$p.MainWindowHandle){throw 'Viewer window not found'}
            Start-Sleep -Milliseconds 850
            $p.Refresh()
            python -I reference/announce-windows.py $p.MainWindowHandle $p.Id
            if($LASTEXITCODE){throw 'Windows live regions failed'}
        }finally{if(!$p.HasExited){$p.Kill()}}
    }
}finally{Pop-Location}
