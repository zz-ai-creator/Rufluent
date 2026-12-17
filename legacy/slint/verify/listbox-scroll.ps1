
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
    Start-Sleep -Milliseconds 90
    $file="$dir/native-$dark-$name.png"
    foreach($attempt in 1..10){
        [void][VmDpi]::Save($h,$file,$false,$true,$true)
        if($name -ne 0){return}
        $frame=[Drawing.Bitmap]::new($file)
        try{
            $background=$frame.GetPixel(0,0).ToArgb()
            for($i=100;$i -lt 200;$i++){
                if($frame.GetPixel($i,294).ToArgb() -ne $background){return}
            }
        }finally{$frame.Dispose()}
        Start-Sleep -Milliseconds 50
    }
    throw "First frame did not paint for case $dark"
}
function Send-TableKey($key,$scan,$up=$false) {
    $code=($scan -shl 16) -bor 1
    if($up){[StateInput]::Send($h,257,$key,($code -bor -1073741824))}
    else{[StateInput]::Send($h,256,$key,$code)}
}
function Assert-TableTitle($prefix) {
    foreach($n in 1..25){
        Start-Sleep -Milliseconds 20
        $app.Refresh()
        if($app.MainWindowTitle -like "List/$prefix"){return}
    }
    throw "Expected List/$prefix observed $($app.MainWindowTitle)"
}
try {
    Push-Location $repo
    $env:SLINT_SCALE_FACTOR='1'
    node reference/listbox-scroll.cjs
    if($LASTEXITCODE){throw 'React reference failed'}
    $dir="$repo/.local/listbox-scroll"
    foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
        $dark=$case.id
        $case|Select-Object dark,rtl,multi,grouped|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
        $app=Start-Process $viewer -WindowStyle Hidden -WorkingDirectory $repo -ArgumentList "--edition 1.19 --style fluent --backend winit-skia-software --load-data .local/listbox-scroll/state.json gallery/only-listbox-scroll.slint" -PassThru
        try {
            Assert-TableTitle "$($case.steps[0].active)/0/000000001000//$($case.steps[0].scroll)/$($case.steps[0].total)"
            $h=$app.MainWindowHandle
            [VmDpi]::AvoidHover($h)
            Send-Pointer 512 2 2
            Start-Sleep -Milliseconds 150
            $index=0
            $keys=@{ArrowUp=@(38,328);ArrowDown=@(40,336);Home=@(36,327);End=@(35,335);PageUp=@(33,329);PageDown=@(34,337);Space=@(32,57);Tab=@(9,15);Enter=@(13,28);Escape=@(27,1)}
            foreach($step in $case.steps){
                if($null -ne $step.target){
                    $x,$y=$step.target
                    if($step.key -in 'move','click'){Send-Pointer 512 $x $y}
                    if($step.key -in 'down','click'){Send-Pointer 513 $x $y 1}
                    if($step.key -in 'up','click'){Send-Pointer 514 $x $y;Start-Sleep -Milliseconds 45;Send-Pointer 512 $x $y}
                }elseif($step.key -ne 'base'){
                    $shift=$step.key -eq 'Shift+Tab'
                    if($shift){Send-TableKey 16 42}
                    $pair=$keys[$step.key.Replace("Shift+","")]
                    Send-TableKey $pair[0] $pair[1]
                    Send-TableKey $pair[0] $pair[1] $true
                    if($shift){Send-TableKey 16 42 $true}
                }
                $expected="$($step.active)/$([int]$step.focus)/$($step.state)/$($step.events)/$($step.scroll)/$($step.total)"
                Assert-TableTitle $expected
                Save-TableFrame $index
                $index++
            }
        }finally{[StateInput]::Restore();if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
    }
    python reference/listbox-scroll.py
    if($LASTEXITCODE){throw 'Listbox comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
