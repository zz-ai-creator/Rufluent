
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
function Save-DrawerFrame($name) {
    Start-Sleep -Milliseconds 160
    [void][VmDpi]::Save($h,"$dir/native-$dark-$name.png",$false,$true,$true)
}
function Send-DrawerKey($key,$scan,$up=$false) {
    $code=($scan -shl 16) -bor 1
    if($up){[StateInput]::Send($h,257,$key,($code -bor -1073741824))}
    else{[StateInput]::Send($h,256,$key,$code)}
}
function Assert-DrawerTitle($prefix) {
    foreach($n in 1..25){
        Start-Sleep -Milliseconds 20
        $app.Refresh()
        if($app.MainWindowTitle -like "Drawer/$prefix"){return}
    }
    throw "Expected Drawer/$prefix observed $($app.MainWindowTitle)"
}
try {
    Push-Location $repo
    $env:SLINT_SCALE_FACTOR='1'
    node reference/nav-drawer.cjs
    if($LASTEXITCODE){throw 'React nav-drawer failed'}
    $dir="$repo/.local/nav-drawer"
    foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
        $dark=$case.id
        @{dark=$case.dark;rtl=$case.rtl;small=$case.small;'at-end'=$case.end}|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
        $app=Start-Process $viewer -WindowStyle Hidden -WorkingDirectory $repo -ArgumentList "--edition 1.19 --style fluent --backend winit-skia-software --load-data .local/nav-drawer/state.json gallery/only-nav-drawer.slint" -PassThru
        try{
            Assert-DrawerTitle "/Home/"
            $h=$app.MainWindowHandle
            [VmDpi]::AvoidHover($h)
            Start-Sleep -Milliseconds 210
            Send-Pointer 512 2 2

            $keys=@{Tab=@(9,15);Enter=@(13,28);Space=@(32,57);Home=@(36,71);End=@(35,79);ArrowDown=@(40,80);ArrowUp=@(38,72);ArrowLeft=@(37,75);ArrowRight=@(39,77)}
            foreach($step in $case.steps){
                if($step.key -is [array]){
                    $x,$y=$step.key
                    Send-Pointer 512 $x $y
                    Send-Pointer 513 $x $y 1
                    Send-Pointer 514 $x $y
                    Send-Pointer 512 1 1
                }elseif($step.key){
                    $key=$keys[$step.key]
                    Send-DrawerKey $key[0] $key[1]
                    Send-DrawerKey $key[0] $key[1] $true
                }
                Assert-DrawerTitle "$($step.events)/$($step.current)/$($step.focus)"
                if($step.frame -in 'closed','reopen'){Start-Sleep -Milliseconds 150}
                Save-DrawerFrame $step.frame
            }
        }finally{[StateInput]::Restore();if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
    }
    python reference/nav-drawer.py
    if($LASTEXITCODE){throw 'Drawer comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
