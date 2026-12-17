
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
function Save-ColorAreaFrame($name) {
    Start-Sleep -Milliseconds 80
    [void][VmDpi]::Save($h,"$dir/native-$dark-$name.png",$false,$true,$true)
}
function Send-ColorAreaKey($key,$scan,$up=$false) {
    $code=($scan -shl 16) -bor 1
    if($up){[StateInput]::Send($h,257,$key,($code -bor -1073741824))}
    else{[StateInput]::Send($h,256,$key,$code)}
}
function Assert-ColorAreaTitle($prefix) {
    foreach($n in 1..25){
        Start-Sleep -Milliseconds 20
        $app.Refresh()
        if($app.MainWindowTitle -like "ColorArea/$prefix"){return}
    }
    throw "Expected ColorArea/$prefix observed $($app.MainWindowTitle)"
}
try {
    Push-Location $repo
    $env:SLINT_SCALE_FACTOR='1'
    node reference/color-area.cjs
    if($LASTEXITCODE){throw 'React color-area failed'}
    $dir="$repo/.local/color-area"
    foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
        $dark=$case.id
        @{dark=$case.dark;rtl=$case.rtl;square=$case.square}|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
        $app=Start-Process $viewer -WindowStyle Hidden -WorkingDirectory $repo -ArgumentList "--edition 1.19 --style fluent --backend winit-skia-software --load-data .local/color-area/state.json gallery/only-color-area.slint" -PassThru
        try{
            Assert-ColorAreaTitle "216/65/80/42/0"
            $h=$app.MainWindowHandle
            [VmDpi]::AvoidHover($h)
            Start-Sleep -Milliseconds 210
            Send-Pointer 512 2 2
            Save-ColorAreaFrame base
            $keys=@{Tab=@(9,15);Enter=@(13,28);Space=@(32,57);Home=@(36,71);End=@(35,79);ArrowDown=@(40,80);ArrowUp=@(38,72);ArrowLeft=@(37,75);ArrowRight=@(39,77)}
            $drag=$false; $saved=$false
            $index=0
            foreach($step in $case.steps){
                if($index++ -eq 6){Save-ColorAreaFrame final}
                if($step.key -is [string]){
                    $key=$keys[$step.key]
                    Send-ColorAreaKey $key[0] $key[1]
                    Send-ColorAreaKey $key[0] $key[1] $true
                }else{
                    if(!$saved){Save-ColorAreaFrame tabbed; $saved=$true}
                    $x,$y,$t=$step.key
                    if($null -ne $t){
                        if(!$drag){Save-ColorAreaFrame clicked; $drag=$true}
                        if($t -eq 0.1){
                            Send-Pointer 512 $x $y
                            Send-Pointer 513 $x $y 1
                        }else{
                            Send-Pointer 512 $x $y 1
                            if($t -eq 0.95){Send-Pointer 514 $x $y}
                        }
                        Assert-ColorAreaTitle $step.title
                        continue
                    }
                    Send-Pointer 512 $x $y
                    Send-Pointer 513 $x $y 1
                    Send-Pointer 514 $x $y
                }
                Assert-ColorAreaTitle $step.title
            }
            Send-Pointer 512 1 1
            Save-ColorAreaFrame drag
        }finally{[StateInput]::Restore();if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
    }
    python reference/color-area.py
    if($LASTEXITCODE){throw 'ColorArea comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
