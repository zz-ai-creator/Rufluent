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
        node reference/nav.cjs
        if($LASTEXITCODE){throw 'React Nav capture failed'}
    }
    $dir="$repo/.local/nav"
    $cases=Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json
    if($cases.Count -ne 16){throw 'Missing React Nav cases'}
    foreach($case in $cases){
        $id=[guid]::NewGuid().ToString('N')
        $log="$dir/dispatch-$($case.id).log"
        $app=Start-Process node -WindowStyle Hidden -WorkingDirectory $repo -ArgumentList "reference/nav-dispatch.cjs $($case.id) $id" -PassThru -RedirectStandardError $log
        try{
            foreach($step in $case.steps){
                if(!$step.frame){continue}
                $marker="$dir/$id-$($step.frame)"
                $deadline=[datetime]::UtcNow.AddSeconds(10)
                while(!(Test-Path -LiteralPath $marker)){
                    if($app.HasExited -or [datetime]::UtcNow -gt $deadline){throw "Missing $marker, see $log"}
                    Start-Sleep -Milliseconds 20
                }
                $expected=Read-VmUtf8 $marker -Raw
                $app.Refresh()
                if($app.MainWindowTitle -ne $expected){throw "Expected $expected observed $($app.MainWindowTitle)"}
                $status=[VmDpi]::Save($app.MainWindowHandle,"$dir/dispatch-$($case.id)-$($step.frame).png",$false,$true,$true)
                if($status -eq 'pending'){throw 'No native frame'}
                Remove-Item -LiteralPath $marker
            }
            if(!$app.WaitForExit(6000) -or $app.ExitCode){throw "Nav dispatch failed, see $log"}
        }finally{if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
    }
    python reference/nav.py --dispatch
    if($LASTEXITCODE){throw 'Nav dispatch comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
