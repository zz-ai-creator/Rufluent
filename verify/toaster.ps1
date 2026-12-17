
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
function Assert-ToasterTitle($prefix,$attempts=25) {
    foreach($n in 1..$attempts){
        Start-Sleep -Milliseconds 20
        $app.Refresh()
        if($app.HasExited){throw "Toaster viewer exited with code $($app.ExitCode)"}
        if($app.MainWindowTitle -like "Toaster$prefix"){return}
    }
    throw "Expected Toaster$prefix observed $($app.MainWindowTitle)"
}
try {
    Push-Location $repo
    $env:SLINT_SCALE_FACTOR='1'
    node reference/toaster.cjs
    if($LASTEXITCODE){throw 'React toaster failed'}
    $dir="$repo/.local/toaster"
    foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
        $dark=$case.id
        $case|Select-Object dark,rtl|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
        $app=Start-Process $viewer -WindowStyle Hidden -WorkingDirectory $repo -ArgumentList "--edition 1.19 --style fluent --backend winit-skia-software --load-data .local/toaster/state.json gallery/only-toaster.slint" -PassThru
        try{
            Assert-ToasterTitle "/8/0" -attempts 150
            $h=$app.MainWindowHandle
            [VmDpi]::AvoidHover($h)
            Start-Sleep -Milliseconds 760
            Send-Pointer 512 2 2

            Save-ToasterFrame base
            $box=$case.boxes|Where-Object {$_[0] -eq 'fui-Link' -and $_[5] -eq 'Seven'}|Select-Object -First 1
            $x=[int]($box[1]+$box[3]/2)
            $y=[int]($box[2]+$box[4]/2)
            Send-Pointer 512 $x $y
            Send-Pointer 513 $x $y 1
            Send-Pointer 514 $x $y
            Send-Pointer 512 1 1
            Assert-ToasterTitle "/7/0"
            Start-Sleep -Milliseconds 700
            Save-ToasterFrame closed
            Send-ToasterKey 9 15
            Send-ToasterKey 9 15 $true
            Send-ToasterKey 9 15
            Send-ToasterKey 9 15 $true
            Start-Sleep -Milliseconds 70
            Send-ToasterKey 46 339
            Send-ToasterKey 46 339 $true
            Start-Sleep -Milliseconds 700
            Assert-ToasterTitle "/6/0"
            Send-ToasterKey 9 15
            Send-ToasterKey 9 15 $true
            Send-ToasterKey 9 15
            Send-ToasterKey 9 15 $true
            Start-Sleep -Milliseconds 70
            Send-ToasterKey 27 1
            Send-ToasterKey 27 1 $true
            Assert-ToasterTitle "/0/0"
        }finally{[StateInput]::Restore();if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
    }
    & "$PSScriptRoot/toaster-live.ps1"
    python reference/toaster.py
    if($LASTEXITCODE){throw 'Toaster comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
