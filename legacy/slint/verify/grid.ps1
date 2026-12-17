param([switch]$Partial,[switch]$Modes,[switch]$Plain,[switch]$Actions)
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
    if($Actions){Start-Sleep -Milliseconds 130}else{Start-Sleep -Milliseconds 50}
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
    $suite=if($Partial){'grid-partial'}elseif($Actions){'grid-actions'}elseif($Plain){'grid-plain'}elseif($Modes){'grid-modes'}else{'grid'}
    $options=if($Partial){'--partial'}elseif($Plain){'--plain'}elseif($Modes){'--modes'}
    if($Actions){node reference/grid-actions.cjs}else{node reference/grid.cjs $options}
    if($LASTEXITCODE){throw 'React table actions failed'}
    if($Partial -or $Modes){& "$PSScriptRoot/native-replay.ps1" -Suite $suite;return}
    $dir="$repo/.local/$suite"
    foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
        $dark=$case.id
        $case|Select-Object partial,dark,rtl,single,@{Name="grouped";Expression={[bool]$Actions}},appearance,subtle,mode,plain,@{Name="static-header";Expression={$_.staticHeader}}|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
        $app=Start-Process $viewer -WindowStyle Hidden -WorkingDirectory $repo -ArgumentList "--edition 1.19 --style fluent --backend winit-skia-software --load-data .local/$suite/state.json gallery/only-grid.slint" -PassThru
        try{
            if($Actions){Assert-TableTitle "-1/-1/D0A0E0/-1/"}else{Assert-TableTitle "-1/-1/D0A0E0"}
            $h=$app.MainWindowHandle
            [VmDpi]::AvoidHover($h)
            Start-Sleep -Milliseconds 180
            Send-Pointer 512 2 2

            $keys=@{Space=@(32,57);ArrowLeft=@(37,331);ArrowRight=@(39,333);Home=@(36,327);End=@(35,335);ArrowDown=@(40,336);ArrowUp=@(38,328);Tab=@(9,15);Delete=@(46,339);Enter=@(13,28);Escape=@(27,1)}
            $index=0
            foreach($step in $case.steps){
                if($null -ne $step.target){
                    $x=$step.target[0];$y=$step.target[1]
                    Send-Pointer 512 $x $y
                    Send-Pointer 513 $x $y 1
                    Send-Pointer 514 $x $y
                    Send-Pointer 512 1 1
                }elseif($step.key -ne 'base'){
                    $ctrl=$step.key -like 'Control+*'
                    $shift=$step.key -like 'Shift+*'
                    if($shift){Send-TableKey 16 42}
                    $pair=$keys[$step.key.Replace("Control+","").Replace("Shift+","")]
                    if($ctrl){Send-TableKey 17 29}
                    Send-TableKey $pair[0] $pair[1]
                    Send-TableKey $pair[0] $pair[1] $true
                    if($ctrl){Send-TableKey 17 29 $true}
                    if($shift){Send-TableKey 16 42 $true}
                }
                $expected="$($step.row)/$($step.col)/$($step.state)"
                if($Actions){$expected+="/$($step.action)/$($step.events)"}
                Assert-TableTitle $expected
                Save-TableFrame $index
                $index++
            }
        }finally{[StateInput]::Restore();if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
    }
    if($Actions){python reference/grid.py --actions}else{python reference/grid.py $options}
    if($LASTEXITCODE){throw 'Table comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
