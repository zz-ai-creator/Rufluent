
. "$PSScriptRoot/../tools/utf8.ps1"
$ErrorActionPreference='Stop'

if(!('VmDpi' -as [type])){
    Add-Type -Path "$PSScriptRoot/dpi.cs" -ReferencedAssemblies System.Drawing.Common,System.Drawing.Primitives,System.Private.Windows.Core,System.Private.Windows.GdiPlus,System.Threading.Thread
}
$repo=Split-Path $PSScriptRoot
$viewer=if($env:SLINT_VIEWER){$env:SLINT_VIEWER}else{"$repo/.local/bin/slint-viewer.exe"}
$old=$env:SLINT_SCALE_FACTOR
try {
    Push-Location $repo
    $env:SLINT_SCALE_FACTOR='1'
    node reference/divider.cjs
    if($LASTEXITCODE){throw 'Divider reference failed'}
    $dir="$repo/.local/divider"
    foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
        $env:SLINT_SCALE_FACTOR=$case.scale.ToString([cultureinfo]::InvariantCulture)
        $case|Select-Object dark,rtl,inset|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
        $app=Start-Process $viewer -WindowStyle Hidden -WorkingDirectory $repo -ArgumentList "--edition 1.19 --style fluent --backend winit-skia-software --load-data .local/divider/state.json gallery/only-divider.slint" -PassThru
        try {
            for($i=0;$i -lt 60 -and !$app.MainWindowHandle;$i++){Start-Sleep -Milliseconds 30;$app.Refresh()}
            if(!$app.MainWindowHandle){throw 'Missing divider window'}
            [VmDpi]::AvoidHover($app.MainWindowHandle)
            Start-Sleep -Milliseconds 240
            foreach($attempt in 1..12){
                $app.Refresh()
                $result=[VmDpi]::Save($app.MainWindowHandle,"$dir/native-$($case.id).png",$false,$true)
                if($result -ne 'pending'){break}
                Start-Sleep -Milliseconds 90
            }
            if($result -eq 'pending'){throw 'Divider frame unavailable'}
        }finally{if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
    }
    python reference/divider.py
    if($LASTEXITCODE){throw 'Divider comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
