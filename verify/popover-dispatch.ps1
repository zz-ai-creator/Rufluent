param([switch]$Replay)
. "$PSScriptRoot/../tools/utf8.ps1"
$ErrorActionPreference='Stop'
if(!('VmDpi' -as [type])){
    Add-Type -Path "$PSScriptRoot/dpi.cs" -ReferencedAssemblies System.Drawing.Common,System.Drawing.Primitives,System.Private.Windows.Core,System.Private.Windows.GdiPlus,System.Threading.Thread
}
$repo=Split-Path $PSScriptRoot
$old=$env:SLINT_SCALE_FACTOR
Push-Location $repo
try {
    $env:SLINT_SCALE_FACTOR='1'
    if(!$Replay){
        node reference/popover.cjs
        if($LASTEXITCODE){throw 'React Popover capture failed'}
    }
    $dir="$repo/.local/popover"
    $cases=Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json
    if($cases.Count -ne 6){throw 'Missing React Popover cases'}
    foreach($case in $cases){
        $id=[guid]::NewGuid().ToString('N')
        $log="$dir/dispatch-$($case.id).log"
        $app=Start-Process node -WindowStyle Hidden -WorkingDirectory $repo -ArgumentList "reference/surface-input.cjs popover $($case.id) $id" -PassThru -RedirectStandardError $log
        try{
            for($i=0;$i -lt $case.steps.Count;$i++){
                $marker="$dir/$id-$i"
                $deadline=[datetime]::UtcNow.AddSeconds(10)
                while(!(Test-Path -LiteralPath $marker)){
                    if($app.HasExited -or [datetime]::UtcNow -gt $deadline){throw "Missing $marker, see $log"}
                    Start-Sleep -Milliseconds 20
                }
                $expected=Read-VmUtf8 $marker -Raw
                $app.Refresh()
                if($app.MainWindowTitle -ne $expected){throw "Expected $expected observed $($app.MainWindowTitle)"}
                $status=[VmDpi]::Save($app.MainWindowHandle,"$dir/dispatch-$($case.id)-$i.png",$false,$true,$true)
                if($status -eq 'pending'){throw 'No native frame'}
                Remove-Item -LiteralPath $marker
            }
            if(!$app.WaitForExit(6000) -or $app.ExitCode){throw "Popover dispatch failed, see $log"}
        }finally{if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
    }
    python reference/popover.py --dispatch
    if($LASTEXITCODE){throw 'Popover dispatch comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
