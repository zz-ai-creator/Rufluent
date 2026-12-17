$ErrorActionPreference='Stop'
. "$PSScriptRoot/../tools/utf8.ps1"
Push-Location (Split-Path $PSScriptRoot)
try {
    node reference/breadcrumb-uia.cjs
    if($LASTEXITCODE){throw 'React breadcrumb states failed'}
    $exe=if($env:SLINT_VIEWER){$env:SLINT_VIEWER}else{(Resolve-Path .local/bin/slint-viewer.exe).Path}
    foreach($rtl in 0,1){
        @{rtl=[bool]$rtl}|ConvertTo-Json|Write-VmUtf8 .local/breadcrumb-uia/state.json
        foreach($page in 'breadcrumb','breadcrumb-provider','breadcrumb-icons'){
            $p=Start-Process $exe -ArgumentList "--edition 1.19 --style fluent --backend winit-skia-software --load-data .local/breadcrumb-uia/state.json gallery/only-$page.slint" -WindowStyle Hidden -PassThru
            try {
                foreach($i in 1..50){
                    Start-Sleep -Milliseconds 100
                    $p.Refresh()
                    if($p.MainWindowHandle){break}
                }
                if(!$p.MainWindowHandle){throw 'Viewer window not found'}
                Start-Sleep -Milliseconds 850
                $p.Refresh()
                python -I reference/breadcrumb-uia.py $p.MainWindowHandle $p.Id $page $rtl
                if($LASTEXITCODE){throw 'Windows breadcrumb states failed'}
            }finally{if(!$p.HasExited){$p.Kill();$p.WaitForExit()}}
        }
    }
}finally{Pop-Location}
