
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
function Save-ToolbarFrame($name) {
    Start-Sleep -Milliseconds 80
    [void][VmDpi]::Save($h,"$dir/native-$dark-$name.png",$false,$true,$true)
}
function Send-ToolbarKey($key,$scan,$up=$false) {
    $code=($scan -shl 16) -bor 1
    if($up){[StateInput]::Send($h,257,$key,($code -bor -1073741824))}
    else{[StateInput]::Send($h,256,$key,$code)}
}
function Assert-ToolbarTitle($prefix) {
    foreach($n in 1..25){
        Start-Sleep -Milliseconds 20
        $app.Refresh()
        if($app.MainWindowTitle -like "Toolbar/$prefix"){return}
    }
    throw "Expected Toolbar/$prefix observed $($app.MainWindowTitle)"
}
try {
    Push-Location $repo
    $env:SLINT_SCALE_FACTOR='1'
    node reference/toolbar-radio.cjs
    if($LASTEXITCODE){throw 'React toolbar-radio failed'}
    $dir="$repo/.local/toolbar-radio"
    foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
        $dark=$case.id
        @{dark=$case.dark;rtl=$case.rtl;scale=@{small=0;medium=1;large=2}[$case.size]}|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
        $app=Start-Process $viewer -WindowStyle Hidden -WorkingDirectory $repo -ArgumentList "--edition 1.19 --style fluent --backend winit-skia-software --load-data .local/toolbar-radio/state.json gallery/only-toolbar-radio.slint" -PassThru
        try{
            Assert-ToolbarTitle "Left//Left"
            $h=$app.MainWindowHandle
            [VmDpi]::AvoidHover($h)
            Start-Sleep -Milliseconds 210
            Send-Pointer 512 2 2
            Save-ToolbarFrame base
            $keys=@{Tab=@(9,15);Enter=@(13,28);Space=@(32,57);Home=@(36,71);End=@(35,79);ArrowDown=@(40,80);ArrowUp=@(38,72);ArrowLeft=@(37,75);ArrowRight=@(39,77)}
            foreach($step in $case.steps){
                $key=$keys[$step.key]
                Send-ToolbarKey $key[0] $key[1]
                Send-ToolbarKey $key[0] $key[1] $true
                Assert-ToolbarTitle "$($step.focus)/$($step.events -join '')/$($step.checked -join '')"
            }
            Save-ToolbarFrame final
            foreach($click in $case.clicks){
                $b=$case.boxes[$click.index]
                $x=[int]($b[1]+$b[3]/2)
                $y=[int]($b[2]+$b[4]/2)
                Send-Pointer 512 $x $y
                Send-Pointer 513 $x $y 1
                Send-Pointer 514 $x $y
                Assert-ToolbarTitle "*/$($click.events -join '')/$($click.checked -join '')"
            }
            Send-Pointer 512 1 1
            Save-ToolbarFrame clicked
        }finally{[StateInput]::Restore();if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
    }
    python reference/toolbar-radio.py
    if($LASTEXITCODE){throw 'Toolbar comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
