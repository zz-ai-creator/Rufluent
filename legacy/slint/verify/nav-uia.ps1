$ErrorActionPreference='Stop'
. "$PSScriptRoot/../tools/utf8.ps1"
Push-Location (Split-Path $PSScriptRoot)
try {
    node reference/nav-uia.cjs
    if($LASTEXITCODE){throw 'Nav React capture failed'}
    $exe=if($env:SLINT_VIEWER){$env:SLINT_VIEWER}else{(Resolve-Path .local/bin/slint-viewer.exe).Path}
    $cases=Read-VmUtf8 .local/nav-uia/tests.json -Raw|ConvertFrom-Json
    if($cases.Count -ne 4){throw 'Expected four Nav cases'}
    for($i=0;$i -lt 4;$i++){
        $cases[$i]|Select-Object rtl,multiple|ConvertTo-Json|Write-VmUtf8 .local/nav-uia/state.json
        $p=Start-Process $exe -ArgumentList "--edition 1.19 --style fluent --backend winit-skia-software --load-data .local/nav-uia/state.json gallery/only-nav.slint" -WindowStyle Hidden -PassThru
        try {
            foreach($attempt in 1..50){
                Start-Sleep -Milliseconds 100
                $p.Refresh()
                if($p.MainWindowHandle){break}
            }
            if(!$p.MainWindowHandle){throw 'Viewer window not found'}
            Start-Sleep -Milliseconds 850
            $p.Refresh()
            python -I reference/nav-uia.py $p.MainWindowHandle $p.Id $i
            if($LASTEXITCODE){throw 'Windows Nav states failed'}
        }finally{if(!$p.HasExited){$p.Kill();$p.WaitForExit()}}
    }
}finally{Pop-Location}
