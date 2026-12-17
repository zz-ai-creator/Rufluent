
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
function Save-DialogFrame($name) {
    Start-Sleep -Milliseconds 50
    [void][VmDpi]::Save($h,"$dir/native-$dark-$name.png",$false,$true,$true)
}
function Send-DialogKey($key,$scan,$up=$false) {
    $code=($scan -shl 16) -bor 1
    if($up){[StateInput]::Send($h,257,$key,($code -bor -1073741824))}
    else{[StateInput]::Send($h,256,$key,$code)}
}
function Assert-DialogTitle($prefix) {
    foreach($n in 1..25){
        Start-Sleep -Milliseconds 20
        $app.Refresh()
        if($app.MainWindowTitle -like "Dialog/$prefix"){return}
    }
    throw "Expected Dialog/$prefix observed $($app.MainWindowTitle)"
}
try {
    Push-Location $repo
    $env:SLINT_SCALE_FACTOR='1'
    node reference/dialog-fit.cjs
    if($LASTEXITCODE){throw 'React dialog-fit failed'}
    $dir="$repo/.local/dialog-fit"
    foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
        $dark=$case.id
        $copy=if($case.long){(1..24|ForEach-Object {"Review item $_"}) -join "`n"}else{""}
        @{dark=$case.dark;rtl=$case.rtl;'frame-width'=$case.width;'frame-height'=$case.height;copy=$copy;start=$case.start}|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
        $app=Start-Process $viewer -WindowStyle Hidden -WorkingDirectory $repo -ArgumentList "--edition 1.19 --style fluent --backend winit-skia-software --load-data .local/dialog-fit/state.json gallery/only-dialog-fit.slint" -PassThru
        try{
            Assert-DialogTitle "/0"
            $h=$app.MainWindowHandle
            [VmDpi]::AvoidHover($h)
            Start-Sleep -Milliseconds 210
            Send-Pointer 512 2 2

            $keys=@{Escape=@(27,1);Tab=@(9,15);Enter=@(13,28);Space=@(32,57);Home=@(36,71);End=@(35,79);ArrowDown=@(40,80);ArrowUp=@(38,72);ArrowLeft=@(37,75);ArrowRight=@(39,77)}
            Send-Pointer 512 64 32
            Send-Pointer 513 64 32 1
            Send-Pointer 514 64 32
            Send-Pointer 512 1 1
            foreach($step in $case.steps){
                if($step.frame -ne 'base'){
                    $key=$keys[$step.frame]
                    Send-DialogKey $key[0] $key[1]
                    Send-DialogKey $key[0] $key[1] $true
                }
                Assert-DialogTitle "Open/$($step.boxes[0][5])"
                Save-DialogFrame $step.frame
            }
        }finally{[StateInput]::Restore();if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
    }
    python reference/dialog-fit.py
    if($LASTEXITCODE){throw 'Dialog comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
