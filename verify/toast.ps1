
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
function Save-ToastFrame($name) {
    Start-Sleep -Milliseconds 50
    [void][VmDpi]::Save($h,"$dir/native-$dark-$name.png",$false,$true,$true)
}
function Send-ToastKey($key,$scan,$up=$false) {
    $code=($scan -shl 16) -bor 1
    if($up){[StateInput]::Send($h,257,$key,($code -bor -1073741824))}
    else{[StateInput]::Send($h,256,$key,$code)}
}
function Assert-ToastTitle($prefix) {
    foreach($n in 1..25){
        Start-Sleep -Milliseconds 20
        $app.Refresh()
        if($app.MainWindowTitle -like "Toast$prefix"){return}
    }
    throw "Expected Toast$prefix observed $($app.MainWindowTitle)"
}
try {
    Push-Location $repo
    $env:SLINT_SCALE_FACTOR='1'
    node reference/toast.cjs
    if($LASTEXITCODE){throw 'React toast failed'}
    $dir="$repo/.local/toast"
    foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
        $dark=$case.id
        $case|Select-Object dark,rtl,inverted|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
        $app=Start-Process $viewer -WindowStyle Hidden -WorkingDirectory $repo -ArgumentList "--edition 1.19 --style fluent --backend winit-skia-software --load-data .local/toast/state.json gallery/only-toast.slint" -PassThru
        try{
            Assert-ToastTitle ""
            $h=$app.MainWindowHandle
            [VmDpi]::AvoidHover($h)
            Start-Sleep -Milliseconds 210
            Send-Pointer 512 2 2

            Save-ToastFrame base
            $links=@($case.boxes|Where-Object {$_[0] -eq 'fui-Link'})
            foreach($index in 1,3){
                $box=$links[$index]
                $x=[int]($box[1]+$box[3]/2)
                $y=[int]($box[2]+$box[4]/2)
                Send-Pointer 512 $x $y
                Send-Pointer 513 $x $y 1
                Send-Pointer 514 $x $y
                if($index -eq 1){
                    Assert-ToastTitle "/Open"
                    Send-Pointer 512 1 1
                    Save-ToastFrame kept
                    Send-ToastKey 9 15
                    Send-ToastKey 9 15 $true
                    Send-ToastKey 13 28
                    Send-ToastKey 13 28 $true
                    Assert-ToastTitle "/Open/Undo/close"
                }else{Assert-ToastTitle "/Open/Undo/close/Dismiss/close"}
            }
            Send-Pointer 512 1 1
            Save-ToastFrame closed
        }finally{[StateInput]::Restore();if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
    }
    python reference/toast.py
    if($LASTEXITCODE){throw 'Toast comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
