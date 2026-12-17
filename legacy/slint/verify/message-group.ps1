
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
function Save-MessageFrame($name) {
    Start-Sleep -Milliseconds 28
    [void][VmDpi]::Save($h,"$dir/native-$dark-$name.png",$false,$true,$true)
}
function Click-Group($x,$y) {
    Send-Pointer 512 $x $y
    Send-Pointer 513 $x $y 1
    Send-Pointer 514 $x $y
    Send-Pointer 512 2 2
    Start-Sleep -Milliseconds 18
}
function Assert-MessageTitle($prefix) {
    foreach($n in 1..25){
        Start-Sleep -Milliseconds 20
        $app.Refresh()
        if($app.MainWindowTitle -like "Group/$prefix"){return}
    }
    throw "Expected Group/$prefix observed $($app.MainWindowTitle)"
}
try {
    Push-Location $repo
    $env:SLINT_SCALE_FACTOR='1'
    node reference/message-group.cjs
    if($LASTEXITCODE){throw 'React message-group failed'}
    $dir="$repo/.local/message-group"
    foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
        $dark=$case.id
        $case|Select-Object dark,both,reduced|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
        $app=Start-Process $viewer -WindowStyle Hidden -WorkingDirectory $repo -ArgumentList "--edition 1.19 --style fluent --backend winit-skia-software --load-data .local/message-group/state.json gallery/only-message-group.slint" -PassThru
        try{
            Assert-MessageTitle ""
            $h=$app.MainWindowHandle
            [VmDpi]::AvoidHover($h)
            Start-Sleep -Milliseconds 320
            Send-Pointer 512 2 2
            Save-MessageFrame base
            Click-Group 435 66
            Save-MessageFrame exit
            Assert-MessageTitle 'a-a'
            Save-MessageFrame removed
            Click-Group 60 196
            Save-MessageFrame enter
            Start-Sleep -Milliseconds 300
            Save-MessageFrame restored
            Click-Group 435 102
            if($case.reduced){Assert-MessageTitle "a-a+b-b"}
            Click-Group 435 66
            if($case.reduced){Assert-MessageTitle 'a-a+b-ba-a'}
            else{Assert-MessageTitle 'a-a+ba-b-a'}
            Save-MessageFrame last
            Click-Group 435 66
            Assert-MessageTitle '*c-c'
            Save-MessageFrame empty
        }finally{[StateInput]::Restore();if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
    }
    python reference/message-group.py
    if($LASTEXITCODE){throw 'Message comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
