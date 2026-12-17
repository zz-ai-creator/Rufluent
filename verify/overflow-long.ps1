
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
function Save-OverflowFrame($name) {
    Start-Sleep -Milliseconds 28
    [void][VmDpi]::Save($h,"$dir/native-$dark-$name.png",$false,$true,$true)
}
function Send-OverflowKey($key,$scan,$up=$false) {
    $code=($scan -shl 16) -bor 1
    if($up){[StateInput]::Send($h,257,$key,($code -bor -1073741824))}
    else{[StateInput]::Send($h,256,$key,$code)}
}
function Assert-OverflowTitle($prefix) {
    foreach($n in 1..25){
        Start-Sleep -Milliseconds 20
        $app.Refresh()
        if($app.MainWindowTitle -like "Long/$prefix"){return}
    }
    throw "Expected Long/$prefix observed $($app.MainWindowTitle)"
}
try {
    Push-Location $repo
    $env:SLINT_SCALE_FACTOR='1'
    node reference/overflow-long.cjs
    if($LASTEXITCODE){throw 'React overflow-long failed'}
    $dir="$repo/.local/overflow-long"
    foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
        $dark=$case.id
        @{dark=$case.dark}|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
        $app=Start-Process $viewer -WindowStyle Hidden -WorkingDirectory $repo -ArgumentList "--edition 1.19 --style fluent --backend winit-skia-software --load-data .local/overflow-long/state.json gallery/only-overflow-long.slint" -PassThru
        try{
            Assert-OverflowTitle "14/-1/"
            $h=$app.MainWindowHandle
            [VmDpi]::AvoidHover($h)
            Start-Sleep -Milliseconds 200
            function Click-Overflow($x,$y){
                Send-Pointer 512 $x $y
                Send-Pointer 513 $x $y 1
                Send-Pointer 514 $x $y
                Send-Pointer 512 540 240
            }
            function Press-Overflow($key,$scan){
                Send-OverflowKey $key $scan
                Send-OverflowKey $key $scan $true
            }
            Save-OverflowFrame base
            $x=32+$case.base[-1][1]
            Click-Overflow $x 36
            Assert-OverflowTitle '14/0/'
            Press-Overflow 35 0x14f
            Assert-OverflowTitle '14/13/'
            Save-OverflowFrame end
            Press-Overflow 13 28
            Assert-OverflowTitle "14/-1/$($case.picked)"
            Save-OverflowFrame return
            Click-Overflow $x 36
            Press-Overflow 36 0x147
            Assert-OverflowTitle '14/0/Zoom'
            Save-OverflowFrame home
            Send-Pointer 512 270 118
            [StateInput]::Send($h,522,(-1200 -shl 16),((118 -shl 16) -bor 270))
            Start-Sleep -Milliseconds 450
            Save-OverflowFrame wheel
            Click-Overflow 278 168
            Assert-OverflowTitle '14/-1/Timeline'
            Click-Overflow 222 274
            Assert-OverflowTitle '14/0/Timeline'
            Assert-OverflowTitle '12/-1/Timeline'
            Save-OverflowFrame wide
            Click-Overflow 72 276
            Assert-OverflowTitle '14/-1/Timeline'
            Click-Overflow $x 36
            Press-Overflow 38 0x148
            Assert-OverflowTitle '14/13/Timeline'
            Press-Overflow 40 0x150
            Assert-OverflowTitle '14/0/Timeline'
            Press-Overflow 27 1
            Assert-OverflowTitle '14/-1/Timeline'
        }finally{[StateInput]::Restore();if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
    }
    python reference/overflow-long.py
    if($LASTEXITCODE){throw 'Overflow comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
