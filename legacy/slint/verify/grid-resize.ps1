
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
    Start-Sleep -Milliseconds 50
    [void][VmDpi]::Save($h,"$dir/native-$dark-$name.png",$false,$true,$true)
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
        if($app.MainWindowTitle -like "Table/$prefix"){return}
    }
    throw "Expected Table/$prefix observed $($app.MainWindowTitle)"
}
try {
    Push-Location $repo
    $env:SLINT_SCALE_FACTOR='1'
    node reference/grid-resize.cjs
    if($LASTEXITCODE){throw 'React table failed'}
    $dir="$repo/.local/grid-resize"
    foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
        $dark=$case.id
        $case|Select-Object dark,rtl,auto,plain,@{Name="resize";Expression={$true}}|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
        $app=Start-Process $viewer -WindowStyle Hidden -WorkingDirectory $repo -ArgumentList "--edition 1.19 --style fluent --backend winit-skia-software --load-data .local/grid-resize/state.json gallery/only-grid.slint" -PassThru
        try{
            Assert-TableTitle "$($case.steps[0].widths -join '/')/0/-1/-1/D0A0E0"
            $h=$app.MainWindowHandle
            [VmDpi]::AvoidHover($h)
            Start-Sleep -Milliseconds 180
            Send-Pointer 512 2 2

            $keys=@{Enter=@(13,28);ArrowUp=@(38,328);ArrowDown=@(40,336);Tab=@(9,15);F2=@(113,60);ArrowLeft=@(37,331);ArrowRight=@(39,333);Escape=@(27,1)}
            $index=0
            foreach($step in $case.steps){
                if($step.key -eq "drag"){
                    $x,$y,$dest=$step.drag
                    Send-Pointer 512 $x $y
                    Send-Pointer 513 $x $y 1
                    Send-Pointer 512 $dest $y 1
                    Start-Sleep -Milliseconds 45
                    Send-Pointer 514 $dest $y
                    Send-Pointer 512 2 2
                }elseif($step.key -eq "click"){
                    $x,$y=$step.drag
                    Send-Pointer 512 $x $y
                    Send-Pointer 513 $x $y 1
                    Send-Pointer 514 $x $y
                    Send-Pointer 512 2 2
                }elseif($step.key -ne "base"){
                    $shift=$step.key.StartsWith("Shift+")
                    $pair=$keys[$step.key.Replace("Shift+","")]
                    if($shift){Send-TableKey 16 42}
                    Send-TableKey $pair[0] $pair[1]
                    Send-TableKey $pair[0] $pair[1] $true
                    if($shift){Send-TableKey 16 42 $true}
                }
                $expected="$($step.widths -join '/')/$($step.sorts)/$($step.row)/$($step.col)/$($step.state)"
                Assert-TableTitle $expected
                Start-Sleep -Milliseconds 190
                Save-TableFrame $index
                $index++
            }
        }finally{[StateInput]::Restore();if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
    }
    python reference/grid-resize.py
    if($LASTEXITCODE){throw 'Table comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
