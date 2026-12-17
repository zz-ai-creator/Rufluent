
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
function Save-SpinFrame($name) {
    Start-Sleep -Milliseconds 80
    [void][VmDpi]::Save($h,"$dir/native-$dark-$name.png",$false,$true,$true)
}
function Send-SpinKey($key,$scan,$up=$false) {
    $code=($scan -shl 16) -bor 1
    if($up){[StateInput]::Send($h,257,$key,($code -bor -1073741824))}
    else{[StateInput]::Send($h,256,$key,$code)}
}
function Assert-SpinTitle($prefix) {
    foreach($n in 1..25){
        Start-Sleep -Milliseconds 20
        $app.Refresh()
        if($app.MainWindowTitle -like "Spin/$prefix"){return}
    }
    throw "Expected Spin/$prefix observed $($app.MainWindowTitle)"
}
try {
    Push-Location $repo
    $env:SLINT_SCALE_FACTOR='1'
    node reference/spin.cjs
    if($LASTEXITCODE){throw 'React spin failed'}
    $dir="$repo/.local/spin"
    foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
        $dark=$case.id
        $case|Select-Object dark,rtl|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
        $app=Start-Process $viewer -WindowStyle Hidden -WorkingDirectory $repo -ArgumentList "--edition 1.19 --style fluent --backend winit-skia-software --load-data .local/spin/state.json gallery/only-spin.slint" -PassThru
        try{
            Assert-SpinTitle ""
            $h=$app.MainWindowHandle
            [VmDpi]::AvoidHover($h)
            Start-Sleep -Milliseconds 210
            Send-Pointer 512 2 2
            Save-SpinFrame base
            $keys=@{'2'=@(50,3);'3'=@(51,4);'4'=@(52,5);Escape=@(27,1);PageUp=@(33,73);PageDown=@(34,81);Tab=@(9,15);Enter=@(13,28);Space=@(32,57);Home=@(36,71);End=@(35,79);ArrowDown=@(40,80);ArrowUp=@(38,72);ArrowLeft=@(37,75);ArrowRight=@(39,77)}
            $n=0
            foreach($step in $case.steps[0..18]){
                if($step.key.StartsWith('click')){
                    $i=[int]$step.key.Substring(5)
                    $box=$case.boxes[$i][2]
                    $x=$box[1]+12
                    $y=$box[2]+6
                    Send-Pointer 512 $x $y
                    if(!$i){Save-SpinFrame hover}
                    Send-Pointer 513 $x $y 1
                    if(!$i){Save-SpinFrame pressed}
                    Send-Pointer 514 $x $y
                }else{
                    $key=$keys[$step.key]
                    Send-SpinKey $key[0] $key[1]
                    Send-SpinKey $key[0] $key[1] $true
                }
                Assert-SpinTitle $step.log
                $n++
                if($n -eq 2){Save-SpinFrame focus}
            }
            Send-Pointer 512 1 1
            Save-SpinFrame final
        }finally{[StateInput]::Restore();if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
        $app=Start-Process $viewer -WindowStyle Hidden -WorkingDirectory $repo -ArgumentList "--edition 1.19 --style fluent --backend winit-skia-software --load-data .local/spin/state.json gallery/only-spin.slint" -PassThru
        try{
            Assert-SpinTitle ""
            $h=$app.MainWindowHandle
            [VmDpi]::AvoidHover($h)
            Start-Sleep -Milliseconds 210
            Send-Pointer 512 2 2
            foreach($step in $case.steps[19..26]){
                $key=$keys[$step.key]
                Send-SpinKey $key[0] $key[1]
                Send-SpinKey $key[0] $key[1] $true
                Assert-SpinTitle $step.log
            }
            Save-SpinFrame edited
        }finally{[StateInput]::Restore();if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
    }
    python reference/spin.py
    if($LASTEXITCODE){throw 'Spin comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
