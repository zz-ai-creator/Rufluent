param([switch]$Replay,[ValidateSet('viewer','text-lcd','text-control')]$RenderProfile='text-lcd')
. "$PSScriptRoot/../tools/utf8.ps1"

$ErrorActionPreference='Stop'
$FocusOnly=$true
. "$PSScriptRoot/window-input.ps1"
if(!('VmDpi' -as [type])){
    Add-Type -Path "$PSScriptRoot/dpi.cs" -ReferencedAssemblies System.Drawing.Common,System.Drawing.Primitives,System.Private.Windows.Core,System.Private.Windows.GdiPlus,System.Threading.Thread
}
$repo=Split-Path $PSScriptRoot
$viewer=if($env:SLINT_VIEWER){$env:SLINT_VIEWER}else{"$repo/.local/bin/slint-viewer.exe"}
$old=@{}
foreach($key in 'RUFLUENT_BACKGROUND_TEST','SLINT_SCALE_FACTOR','SLINT_BACKEND','SLINT_STYLE','RUFLUENT_LCD'){
    $old[$key]=[Environment]::GetEnvironmentVariable($key)
}
function Save-TableFrame($name) {
    Start-Sleep -Milliseconds 90
    [void][VmDpi]::Save($h,"$dir/native-$dark-$name.png",$false,$true,$true)
}
function Send-TableKey($key,$scan,$up=$false) {
    $code=($scan -shl 16) -bor 1
    if($up){[StateInput]::Send($h,257,$key,($code -bor -1073741824))}
    else{[StateInput]::Send($h,256,$key,$code)}
}
function Assert-TableTitle($prefix) {
    foreach($n in 1..25){
        Start-Sleep -Milliseconds 20
        $app.Refresh()
        $target=if($h -eq [IntPtr]::Zero){[VmDpi]::Fixture($app.Id,'Info/')}else{$h}
        $observed=[VmDpi]::Title($target)
        if($observed -ceq "Info/$prefix"){return $target}
    }
    throw "Case $dark/$index expected Info/$prefix observed $observed"
}
try {
    Push-Location $repo
    $env:SLINT_SCALE_FACTOR='1'
    if(!$Replay){
        node reference/popover.cjs
        if($LASTEXITCODE){throw 'React reference failed'}
    }
    $dir="$repo/.local/popover"
    if($RenderProfile -ne 'viewer'){
        $env:RUFLUENT_BACKGROUND_TEST='1'
        $env:SLINT_BACKEND='winit-skia-software'
        $env:SLINT_STYLE='fluent'
        $env:RUFLUENT_LCD=if($RenderProfile -eq 'text-lcd'){'rgb'}else{$null}
        python -I tools/windows-lcd.py
        if($LASTEXITCODE){throw 'LCD preparation failed'}
        cargo build --locked --bin popover-lcd --manifest-path verify/text-lcd/Cargo.toml --target-dir .local/text-cargo
        if($LASTEXITCODE){throw 'Popover build failed'}
        $dir=(New-Item -ItemType Directory -Force ".local/$RenderProfile/popover").FullName
    }
    foreach($case in (Read-VmUtf8 ".local/popover/tests.json" -Raw|ConvertFrom-Json)){
        foreach($trial in 1..3){
            $dark=$case.id
            if($RenderProfile -eq 'viewer'){
                $case|Select-Object dark,rtl,mode,appearance,size|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
                $app=Start-Process $viewer -WindowStyle Hidden -WorkingDirectory $repo -ArgumentList "--edition 1.19 --style fluent --backend winit-skia-software --load-data .local/popover/state.json gallery/only-popover.slint" -PassThru
            }else{
                $run=[guid]::NewGuid().ToString('N')
                $actions=foreach($step in $case.steps){
                    if($step.target){"$($step.key) $($step.target -join ' ')"}else{$step.key}
                }
                ($actions -join [Environment]::NewLine)|Write-VmUtf8 "$dir/steps-$run.txt" -NoNewline
                $opts="$([int]$case.dark) $([int]$case.rtl) $($case.mode) $($case.appearance) $($case.size) .local/$RenderProfile/popover $run"
                $app=Start-Process .local/text-cargo/debug/popover-lcd.exe -WindowStyle Hidden -WorkingDirectory $repo -ArgumentList $opts -PassThru
            }
            try {
                $h=[IntPtr]::Zero
                $h=Assert-TableTitle '0none'
                [VmDpi]::AvoidHover($h)
                if($RenderProfile -eq "viewer"){Send-Pointer 512 2 2}
                Start-Sleep -Milliseconds 150
                if($RenderProfile -ne 'viewer'){
                    [StateInput]::Send($h,134,1,0)
                    [StateInput]::Send($h,7,0,0)
                }
                $index=0
                $keys=@{ContextMenu=@(93,349);F10=@(121,68);Space=@(32,57);Tab=@(9,15);Enter=@(13,28);Escape=@(27,1)}
                foreach($step in $case.steps){
                    if($RenderProfile -ne 'viewer'){
                        $marker="$dir/ready-$run-$index"
                        $watch=[Diagnostics.Stopwatch]::StartNew()
                        while(!(Test-Path -LiteralPath $marker)){
                            if($app.HasExited -or $watch.ElapsedMilliseconds -gt 7000){throw "Missing frame $dark/$index"}
                            Start-Sleep -Milliseconds 15
                        }
                    }elseif($null -ne $step.target){
                        $x,$y=$step.target
                        if($step.key -eq 'right'){Send-Pointer 512 $x $y; Send-Pointer 516 $x $y 2; Send-Pointer 517 $x $y}
                        if($step.key -in 'move','click'){Send-Pointer 512 $x $y}
                        if($step.key -in 'down','click'){Send-Pointer 513 $x $y 1}
                        if($step.key -in 'up','click'){Send-Pointer 514 $x $y;Start-Sleep -Milliseconds 45;Send-Pointer 512 $x $y}
                    }elseif($step.key -notin 'base','wait'){
                        $shift=$step.key.StartsWith('Shift+')
                        if($shift){Send-TableKey 16 42}
                        $pair=$keys[$step.key.Replace('Shift+','')]
                        Send-TableKey $pair[0] $pair[1]
                        Send-TableKey $pair[0] $pair[1] $true
                        if($shift){Send-TableKey 16 42 $true}
                    }
                    if($RenderProfile -eq 'viewer'){
                        if($step.key -eq 'Escape' -and $case.mode -eq 'context' -and $case.steps[$index-1].key -eq 'right'){
                            Start-Sleep -Milliseconds 50
                            Send-Pointer 512 $x $y
                        }
                        Start-Sleep -Milliseconds $step.wait
                    }
                    $expected="$([int]$step.open)$($step.focus)"
                    [void](Assert-TableTitle $expected)
                    Save-TableFrame $index
                    if($RenderProfile -ne 'viewer'){Remove-Item -LiteralPath $marker}
                    $index++
                }
                break
            }catch{
                if($trial -ge 3 -or $_.Exception.Message -notlike '*expected Info/*'){throw}
                Write-Warning "$($_.Exception.Message). Replaying the entire case."
            }finally{[StateInput]::Restore();if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
        }
    }
    python -I reference/popover.py --profile $RenderProfile
    if($LASTEXITCODE){throw 'Popover comparison failed'}
}finally{
    foreach($key in $old.Keys){[Environment]::SetEnvironmentVariable($key,$old[$key])}
    Pop-Location
}
