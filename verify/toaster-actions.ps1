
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
function Save-ToasterFrame($name) {
    Start-Sleep -Milliseconds 50
    [void][VmDpi]::Save($h,"$dir/native-$dark-$name.png",$false,$true,$true)
}
function Send-ToasterKey($key,$scan,$up=$false) {
    $code=($scan -shl 16) -bor 1
    if($up){[StateInput]::Send($h,257,$key,($code -bor -1073741824))}
    else{[StateInput]::Send($h,256,$key,$code)}
}
function Assert-ToasterTitle($prefix) {
    foreach($n in 1..25){
        Start-Sleep -Milliseconds 20
        $app.Refresh()
        if($app.MainWindowTitle -like "Focus/$prefix"){return}
    }
    throw "Expected Focus/$prefix observed $($app.MainWindowTitle)"
}
try {
    Push-Location $repo
    $env:SLINT_SCALE_FACTOR='1'
    node reference/toaster-actions.cjs
    if($LASTEXITCODE){throw 'React toaster failed'}
    $dir="$repo/.local/toaster-actions"
    foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
        $dark=$case.id
        $case|Select-Object dark,rtl,trigger,secondary,@{n="lifetime";e={if($case.id -eq 0){1800}else{-1}}}|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
        $app=Start-Process $viewer -WindowStyle Hidden -WorkingDirectory $repo -ArgumentList "--edition 1.19 --style fluent --backend winit-skia-software --load-data .local/toaster-actions/state.json gallery/only-toaster-actions.slint" -PassThru
        try{
            Assert-ToasterTitle "origin/"
            $h=$app.MainWindowHandle
            [VmDpi]::AvoidHover($h)
            Start-Sleep -Milliseconds 760
            Send-Pointer 512 2 2

            $keys=@{Space=@(32,57);F6=@(117,64);ArrowDown=@(40,336);ArrowUp=@(38,328);Tab=@(9,15);Delete=@(46,339);Enter=@(13,28);Escape=@(27,1)}
            $index=0
            foreach($step in $case.steps){
                if($step.key -eq 'Hold'){Start-Sleep -Milliseconds 2050}
                else{
                    $shift=$step.key -eq 'Shift+Tab'
                    $pair=$keys[$step.key.Replace('Shift+','')]
                    if($shift){Send-ToasterKey 16 42}
                    Send-ToasterKey $pair[0] $pair[1]
                    Send-ToasterKey $pair[0] $pair[1] $true
                    if($shift){Send-ToasterKey 16 42 $true}
                    if($step.key -eq 'Escape'){Start-Sleep -Milliseconds 720}
                }
                $expected="$($step.name)/$($step.actions)"
                Assert-ToasterTitle $expected
                Save-ToasterFrame $index
                $index++
            }
        }finally{[StateInput]::Restore();if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
    }
    python reference/toaster-actions.py
    if($LASTEXITCODE){throw 'Toaster comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
