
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
        if($app.MainWindowTitle -like "Overflow/$prefix"){return}
    }
    throw "Expected Overflow/$prefix observed $($app.MainWindowTitle)"
}
try {
    Push-Location $repo
    $env:SLINT_SCALE_FACTOR='1'
    node reference/overflow.cjs
    if($LASTEXITCODE){throw 'React overflow failed'}
    $dir="$repo/.local/overflow"
    foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
        $dark=$case.id
        @{dark=$case.dark;rtl=$case.rtl;vertical=$case.vertical;start=$case.start;minimum=$case.min}|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
        $app=Start-Process $viewer -WindowStyle Hidden -WorkingDirectory $repo -ArgumentList "--edition 1.19 --style fluent --backend winit-skia-software --load-data .local/overflow/state.json gallery/only-overflow.slint" -PassThru
        try{
            Assert-OverflowTitle "0/*"
            $h=$app.MainWindowHandle
            [VmDpi]::AvoidHover($h)
            Start-Sleep -Milliseconds 200
            function Click-Overflow($x,$y){
                Send-Pointer 512 $x $y
                Send-Pointer 513 $x $y 1
                Send-Pointer 514 $x $y
                Send-Pointer 512 300 200
            }
            $n=0
            foreach($step in $case.steps){
                if($n){Click-Overflow 300 262}
                Assert-OverflowTitle "$n/$($step.labels)/*"
                Save-OverflowFrame $n
                if($n -eq 2){
                    Click-Overflow 164 262
                    Assert-OverflowTitle "2/$($case.swapped)/*"
                    Save-OverflowFrame swap
                    Click-Overflow 164 262
                    Assert-OverflowTitle "2/$($step.labels)/*"
                }
                if($n -eq 2 -and !$case.id){
                    Click-Overflow 132 36
                    Save-OverflowFrame open
                    Send-OverflowKey 40 80
                    Send-OverflowKey 40 80 $true
                    Send-OverflowKey 13 28
                    Send-OverflowKey 13 28 $true
                    Assert-OverflowTitle '2/*/italic'
                }
                $n++
            }
        }finally{[StateInput]::Restore();if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
    }
    python reference/overflow.py
    if($LASTEXITCODE){throw 'Overflow comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
