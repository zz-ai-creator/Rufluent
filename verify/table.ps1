param([switch]$Provider,[switch]$Replay)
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
    $page=if($Provider){'table-provider'}else{'table'}
    $flag=if($Provider){'--provider'}else{'--standard'}
    if($Provider){
        node tools/provider.cjs gallery/only-table-provider.slint.in --check
        if($LASTEXITCODE){throw 'Stale table template'}
        node reference/table-control.cjs
        if($LASTEXITCODE){throw 'Controlled sort failed'}
    }
    if(!$Replay){
        node reference/table.cjs $flag
        if($LASTEXITCODE){throw 'React table failed'}
    }
    $dir="$repo/.local/$page"
    foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
        $dark=$case.id
        $params=if($Provider){$case|Select-Object scheme,rtl,flex}else{$case|Select-Object dark,rtl,flex}
        $params|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
        if($case.scheme -gt 1){
            & $viewer --edition 1.19 --style fluent --backend winit-skia-software --load-data "$dir/state.json" --screenshot "$dir/native-$dark-0.png" "gallery/only-$page.slint"
            if($LASTEXITCODE){throw "Render failed $dark"}
            continue
        }
        $app=Start-TableViewer $viewer $repo $page
        try{
            $h=Assert-TableTitle "-1/Design/Assets/Export/none" $app
            [VmDpi]::AvoidHover($h)
            Start-Sleep -Milliseconds 180
            Send-Pointer 512 2 2

            $keys=@{Space=@(32,57);F6=@(117,64);ArrowDown=@(40,336);ArrowUp=@(38,328);Tab=@(9,15);Delete=@(46,339);Enter=@(13,28);Escape=@(27,1)}
            $index=0
            foreach($step in $case.steps){
                if($step.key -ne "base"){
                    $pair=$keys[$step.key]
                    Send-TableKey $pair[0] $pair[1]
                    Send-TableKey $pair[0] $pair[1] $true
                }
                $expected="$($step.sort)/$($step.ordered -join '/')/$($step.direction)"
                $null=Assert-TableTitle $expected $app
                Save-TableFrame $index
                $index++
            }
        }finally{[StateInput]::Restore();if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
    }
    python reference/table.py $flag
    if($LASTEXITCODE){throw 'Table comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
