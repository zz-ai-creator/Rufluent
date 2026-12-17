param([switch]$PhysicalPointer,[switch]$WindowMessages)
. "$PSScriptRoot/../tools/utf8.ps1"

$ErrorActionPreference='Stop'
$FocusOnly=!$PhysicalPointer
. "$PSScriptRoot/window-input.ps1"
if(!('VmDpi' -as [type])){
    Add-Type -Path "$PSScriptRoot/dpi.cs" -ReferencedAssemblies System.Drawing.Common,System.Drawing.Primitives,System.Private.Windows.Core,System.Private.Windows.GdiPlus,System.Threading.Thread
}
$repo=Split-Path $PSScriptRoot
$viewer=if($env:SLINT_VIEWER){$env:SLINT_VIEWER}else{"$repo/.local/bin/slint-viewer.exe"}
$old=$env:SLINT_SCALE_FACTOR
function Save-MenuFrame($name) {
    Start-Sleep -Milliseconds 65
    $file="$dir/native-$dark-$name.png"
    foreach($attempt in 1..10){
        [void][VmDpi]::Save($h,$file,$false,$true,$true)
        if($name -ne 0){return}
        $frame=[Drawing.Bitmap]::new($file)
        try{
            $background=$frame.GetPixel(0,0).ToArgb()
            for($i=24;$i -lt 276;$i++){
                if($frame.GetPixel($i,32).ToArgb() -ne $background){return}
            }
        }finally{$frame.Dispose()}
        Start-Sleep -Milliseconds 50
    }
    throw "First frame did not paint for case $dark"
}
function Send-MenuKey($key,$scan,$up=$false) {
    $code=($scan -shl 16) -bor 1
    if($up){[StateInput]::Send($h,257,$key,($code -bor -1073741824))}
    else{[StateInput]::Send($h,256,$key,$code)}
}
function Assert-MenuTitle($prefix) {
    foreach($n in 1..25){
        Start-Sleep -Milliseconds 20
        $app.Refresh()
        if($app.MainWindowTitle -like "Trigger/$prefix"){return}
    }
    throw "Expected Trigger/$prefix observed $($app.MainWindowTitle)"
}
try {
    Push-Location $repo
    $env:SLINT_SCALE_FACTOR='1'
    node reference/menu-trigger.cjs
    if($LASTEXITCODE){throw 'React reference failed'}
    if(!$PhysicalPointer -and !$WindowMessages){
        & "$PSScriptRoot/menu-trigger-native.ps1"
        return
    }
    $dir="$repo/.local/menu-trigger"
    foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
        $dark=$case.id
        $case|Select-Object dark,context,disabled,arrow,hover,persist|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
        foreach($trial in 1..3){
            $app=Start-Process $viewer -WindowStyle Hidden -WorkingDirectory $repo -ArgumentList "--edition 1.19 --style fluent --backend winit-skia-software --load-data .local/menu-trigger/state.json gallery/only-menu-trigger.slint" -PassThru
            try {
                Assert-MenuTitle 'other/'
                $h=$app.MainWindowHandle
                [VmDpi]::AvoidHover($h)
                Send-Pointer 512 1 1
                Start-Sleep -Milliseconds 150
                $index=0
                $keys=@{ContextMenu=@(93,349);F10=@(121,68);ArrowLeft=@(37,331);ArrowRight=@(39,333);ArrowUp=@(38,328);ArrowDown=@(40,336);Home=@(36,327);End=@(35,335);PageUp=@(33,329);PageDown=@(34,337);Space=@(32,57);Tab=@(9,15);Enter=@(13,28);Escape=@(27,1)}
                foreach($step in $case.steps){
                    if($null -ne $step.target){
                        $x,$y=$step.target
                        Send-Pointer 512 $x $y
                        if($step.key -in 'click','outside','pick'){Send-Pointer 513 $x $y 1;Send-Pointer 514 $x $y
                            # Winit refreshes hit testing from the OS cursor on release.
                            # Reassert the simulated position once the popup exists.
                            Start-Sleep -Milliseconds 65
                            Send-Pointer 512 $x $y
                        }
                        if($step.key -eq 'right'){Send-Pointer 516 $x $y 2;Send-Pointer 517 $x $y}
                    }elseif($step.key -ne 'base'){
                        $shift=$step.key.StartsWith('Shift+')
                        if($shift){Send-MenuKey 16 42}
                        $pair=$keys[$step.key.Replace("Shift+","")]
                        Send-MenuKey $pair[0] $pair[1]
                        Send-MenuKey $pair[0] $pair[1] $true
                        if($shift){Send-MenuKey 16 42 $true}
                    }
                    if($case.hover){Start-Sleep -Milliseconds 875}
                    $state=if($step.open){$step.active}else{$step.focus}
                    $expected="$state/$($step.events)"
                    Assert-MenuTitle $expected
                    Save-MenuFrame $index
                    $index++
                }
                break
            }catch{
                # Replay the entire case if the test window lost focus during capture.
                if($trial -eq 3 -or $_.Exception.Message -notmatch 'observed Trigger/other/'){throw}
                Write-Warning "Focus lost at case $dark step $index. Replaying all steps."
            }finally{[StateInput]::Restore();if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
        }
    }
    python reference/menu-trigger.py
    if($LASTEXITCODE){throw 'Trigger comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
