
. "$PSScriptRoot/../tools/utf8.ps1"
$ErrorActionPreference='Stop'
$FocusOnly=$false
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
                if($frame.GetPixel($i,168).ToArgb() -ne $background){return}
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
        if($app.MainWindowTitle -like "Split/$prefix"){return}
    }
    throw "Expected Split/$prefix observed $($app.MainWindowTitle)"
}
try {
    Push-Location $repo
    $env:SLINT_SCALE_FACTOR='1'
    node reference/menu-split.cjs
    if($LASTEXITCODE){throw 'React reference failed'}
    $dir="$repo/.local/menu-split"
    foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
        $dark=$case.id
        $case|Select-Object dark,rtl,disabled|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
        foreach($trial in 1..3){
            $app=Start-Process $viewer -WindowStyle Hidden -WorkingDirectory $repo -ArgumentList "--edition 1.19 --style fluent --backend winit-skia-software --load-data .local/menu-split/state.json gallery/only-menu-split.slint" -PassThru
            try {
                Assert-MenuTitle "$($case.steps[0].active)/"
                $h=$app.MainWindowHandle
                [VmDpi]::AvoidHover($h)
                Send-Pointer 512 2 2
                Start-Sleep -Milliseconds 150
                $index=0
                $keys=@{ArrowLeft=@(37,331);ArrowRight=@(39,333);ArrowUp=@(38,328);ArrowDown=@(40,336);Home=@(36,327);End=@(35,335);PageUp=@(33,329);PageDown=@(34,337);Space=@(32,57);Tab=@(9,15);Enter=@(13,28);Escape=@(27,1)}
                foreach($step in $case.steps){
                    if($null -ne $step.target){
                        $x,$y=$step.target
                        if($step.key -in 'move','click'){Send-Pointer 512 $x $y}
                        if($step.key -in 'down','click'){Send-Pointer 513 $x $y 1}
                        if($step.key -in 'up','click'){Send-Pointer 514 $x $y;Start-Sleep -Milliseconds 45;Send-Pointer 512 $x $y}
                    }elseif($step.key -ne 'base'){
                        $shift=$step.key -eq 'Shift+Tab'
                        if($shift){Send-MenuKey 16 42}
                        $pair=$keys[$step.key.Replace("Shift+","")]
                        Send-MenuKey $pair[0] $pair[1]
                        Send-MenuKey $pair[0] $pair[1] $true
                        if($shift){Send-MenuKey 16 42 $true}
                    }
                    $expected="$($step.active)/$($step.events)"
                    Assert-MenuTitle $expected
                    Save-MenuFrame $index
                    $index++
                }
                break
            }catch{
                # Replay the entire case if the test window lost focus during capture.
                if($trial -eq 3 -or $_.Exception.Message -notmatch 'observed Split/-1/'){throw}
                Write-Warning "Focus lost at case $dark step $index. Replaying all steps."
            }finally{[StateInput]::Restore();if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
        }
    }
    python reference/menu-split.py
    if($LASTEXITCODE){throw 'Split comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
