param([switch]$Replay)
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
. "$PSScriptRoot/table-window.ps1"
try {
    Push-Location $repo
    $env:SLINT_SCALE_FACTOR='1'
    if(!$Replay){
        node reference/table-combined.cjs
        if($LASTEXITCODE){throw 'React table actions failed'}
    }
    $dir="$repo/.local/table-combined"
    foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
        $dark=$case.id
        $case|Select-Object dark,rtl,flex|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
        $app=Start-TableViewer $viewer $repo table-combined
        try{
            $h=Assert-TableTitle "D0A0E0//none" $app
            [VmDpi]::AvoidHover($h)
            Start-Sleep -Milliseconds 180
            Send-Pointer 512 2 2

            $keys=@{Space=@(32,57);F6=@(117,64);ArrowDown=@(40,336);ArrowUp=@(38,328);Tab=@(9,15);Delete=@(46,339);Enter=@(13,28);Escape=@(27,1)}
            $index=0
            foreach($step in $case.steps){
                if($null -ne $step.target){
                    $x=$step.target[0];$y=$step.target[1]
                    Send-Pointer 512 $x $y
                    Send-Pointer 513 $x $y 1
                    Send-Pointer 514 $x $y
                    Send-Pointer 512 1 1
                }elseif($step.key -ne 'base'){
                    $shift=$step.key -eq 'Shift+Tab'
                    $pair=$keys[$step.key.Replace("Shift+","")]
                    if($shift){Send-TableKey 16 42}
                    Send-TableKey $pair[0] $pair[1]
                    Send-TableKey $pair[0] $pair[1] $true
                    if($shift){Send-TableKey 16 42 $true}
                }
                $expected="$($step.state)/$($step.focus)"
                $null=Assert-TableTitle $expected $app
                Save-TableFrame $index
                $index++
            }
        }finally{[StateInput]::Restore();if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
    }
    python reference/table-combined.py
    if($LASTEXITCODE){throw 'Table comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
