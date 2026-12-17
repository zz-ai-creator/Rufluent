
. "$PSScriptRoot/../tools/utf8.ps1"
$ErrorActionPreference='Stop'
$FocusOnly=$true
. "$PSScriptRoot/window-input.ps1"
if(!('VmDpi' -as [type])){
    Add-Type -Path "$PSScriptRoot/dpi.cs" -ReferencedAssemblies System.Drawing.Common,System.Drawing.Primitives,System.Private.Windows.Core,System.Private.Windows.GdiPlus,System.Threading.Thread
}
$repo=Split-Path $PSScriptRoot
$viewer=if($env:SLINT_VIEWER){$env:SLINT_VIEWER}else{"$repo/.local/bin/slint-viewer.exe"}
$old=$env:SLINT_SCALE_FACTOR
function Save-TableFrame($name) {

    [void][VmDpi]::Save($h,"$dir/native-$dark-$name.png",$false,$true,$true)
}
function Send-TableKey($key,$scan,$up=$false) {
    $code=($scan -shl 16) -bor 1
    if($up){[StateInput]::Send($h,257,$key,($code -bor -1073741824))}
    else{[StateInput]::Send($h,256,$key,$code)}
}
try {
    Push-Location $repo
    $env:SLINT_SCALE_FACTOR='1'
    node reference/tooltip.cjs
    if($LASTEXITCODE){throw 'React tooltip failed'}
    $dir="$repo/.local/tooltip"
    $results=@()
    foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
        $dark=$case.id
        $case|Select-Object dark,rtl,arrow,inverted,top,side,caption|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
        $app=Start-Process $viewer -WindowStyle Hidden -WorkingDirectory $repo -ArgumentList "--edition 1.19 --style fluent --backend winit-skia-software --load-data .local/tooltip/state.json gallery/only-tooltip.slint" -PassThru
        try{
            foreach($n in 1..40){
                Start-Sleep -Milliseconds 25
                $app.Refresh()
                if($app.MainWindowTitle -eq 'Tip/hidden'){break}
            }
            $h=$app.MainWindowHandle
            if(!$h){throw 'No tooltip window'}
            [VmDpi]::AvoidHover($h)
            Send-Pointer 512 2 2
            Start-Sleep -Milliseconds 140
            $index=0
            foreach($step in $case.steps){
                if($step.key -eq 'move'){Send-Pointer 512 $step.target[0] $step.target[1]}
                elseif($step.key -ne 'wait'){
                    $shift=$step.key -eq 'Shift+Tab'
                    if($shift){Send-TableKey 16 42}
                    $key,$scan=if($step.key -eq 'Escape'){27,1}else{9,15}
                    Send-TableKey $key $scan
                    Send-TableKey $key $scan $true
                    if($shift){Send-TableKey 16 42 $true}
                }
                Start-Sleep -Milliseconds $step.wait
                $app.Refresh()
                $observed=$app.MainWindowTitle
                if(($observed -ne 'Tip/hidden') -ne ($null -ne $step.box)){throw "Case $dark step $index $observed"}
                if($step.box){Save-TableFrame $index}
                $results+=$observed
                $index++
            }
        }finally{[StateInput]::Restore();if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
    }
    $results|ConvertTo-Json|Write-VmUtf8 "$dir/native.json"
    python reference/tooltip.py
    if($LASTEXITCODE){throw 'Tooltip comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
