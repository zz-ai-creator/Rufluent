param([switch]$PrivateDesktop,[switch]$Replay,[switch]$Multiline,[ValidateSet(100,125,150,175,200)][int]$Scale=100)
. "$PSScriptRoot/../tools/utf8.ps1"
$ErrorActionPreference='Stop'
if(!$PrivateDesktop){
    $prevMulti=$env:MENU_MULTILINE
    $prevReplay=$env:MENU_SPLIT_REPLAY
    $previous=$env:MENU_SPLIT_SCALE
    try {
        $env:MENU_MULTILINE=[int]$Multiline.IsPresent
        $env:MENU_SPLIT_REPLAY=[int]$Replay.IsPresent
        $env:MENU_SPLIT_SCALE=$Scale
        python "$PSScriptRoot/../reference/select-desktop.py" menu-split
    }finally{$env:MENU_MULTILINE=$prevMulti;$env:MENU_SPLIT_SCALE=$previous;$env:MENU_SPLIT_REPLAY=$prevReplay}
    if($LASTEXITCODE){throw 'Split menu verification failed on the private desktop'}
    return
}
if($env:MENU_SPLIT_SCALE){$Scale=[int]$env:MENU_SPLIT_SCALE}
$old=$env:SLINT_SCALE_FACTOR
$FocusOnly=$true
. "$PSScriptRoot/window-input.ps1"
if(!('VmDpi' -as [type])){
    Add-Type -Path "$PSScriptRoot/dpi.cs" -ReferencedAssemblies System.Drawing.Common,System.Drawing.Primitives,System.Private.Windows.Core,System.Private.Windows.GdiPlus,System.Threading.Thread
}
$repo=Split-Path $PSScriptRoot
function Save-MenuFrame($name) {
    Start-Sleep -Milliseconds 65
    $file="$dir/native-$dark-$name.png"
    foreach($attempt in 1..10){
        [void][VmDpi]::Save($h,$file,$false,$true,$true)
        if($name -ne 0){return}
        $frame=[Drawing.Bitmap]::new($file)
        try{
            $background=$frame.GetPixel(0,0).ToArgb()
            for($i=24*$Scale/100;$i -lt 276*$Scale/100;$i++){
                if($frame.GetPixel($i,(36*$Scale/100)).ToArgb() -ne $background){return}
            }
        }finally{$frame.Dispose()}
        Start-Sleep -Milliseconds 50
    }
    throw "First frame did not paint for case $dark"
}
function Send-MenuKey($key,$scan,$up=$false) {
    $code=($scan -shl 16) -bor 1
    if($up){[StateInput]::Send($h,257,$key,($code -bor -1073741824))}
    else{[StateInput]::Send($h,256,$key,$code)}
}
function Assert-MenuTitle($prefix,[int]$Attempts=90) {
    foreach($n in 1..$Attempts){
        if($app.HasExited){
            $detail=Get-Content "$dir/node-error.log" -Raw
            throw "Menu renderer exited with code $($app.ExitCode). $detail"
        }
        Start-Sleep -Milliseconds 20
        $h=[VmDpi]::Fixture($app.Id,'Split/')
        if([VmDpi]::Title($h) -like "Split/$prefix"){return}
    }
    throw "Expected Split/$prefix observed $([VmDpi]::Title($h))"
}
try {
    Push-Location $repo
    $env:SLINT_SCALE_FACTOR=($Scale/100).ToString([Globalization.CultureInfo]::InvariantCulture)
    if($env:MENU_SPLIT_REPLAY -ne '1'){
        node reference/menu-split.cjs
        if($LASTEXITCODE){throw 'React reference failed'}
    }
    $dir="$repo/.local/menu-split/$Scale"
    if($env:MENU_MULTILINE -eq "1"){$dir+="-multi"}
    foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
        $dark=$case.id
        $case|Select-Object id,dark,rtl,disabled,multiline|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
        foreach($trial in 1..3){
            $token=[Guid]::NewGuid().ToString("N")
            $app=Start-Process node -WindowStyle Hidden -WorkingDirectory $repo -ArgumentList "reference/menu-split-input.cjs $token" -PassThru -RedirectStandardError "$dir/node-error.log"
            try {
                $marker="$dir/pointer-$token"
                Assert-MenuTitle "$($case.steps[0].active)/" -Attempts 400
                $h=[VmDpi]::Fixture($app.Id,'Split/')
                Start-Sleep -Milliseconds 150
                $index=0
                $keys=@{g=@(71,34);s=@(83,31);l=@(76,38);ArrowLeft=@(37,331);ArrowRight=@(39,333);ArrowUp=@(38,328);ArrowDown=@(40,336);Home=@(36,327);End=@(35,335);PageUp=@(33,329);PageDown=@(34,337);Space=@(32,57);Tab=@(9,15);Enter=@(13,28);Escape=@(27,1)}
                foreach($step in $case.steps){
                    if($null -ne $step.target){
                        [IO.File]::WriteAllText("$marker.$index","")
                        $deadline=[DateTime]::UtcNow.AddSeconds(2)
                        while(!(Test-Path "$marker.$index.ack")){
                            if([DateTime]::UtcNow -gt $deadline){throw "No pointer acknowledgement at step $index"}
                            Start-Sleep -Milliseconds 10
                        }
                    }elseif($step.key -ne 'base'){
                        $shift=$step.key -eq 'Shift+Tab'
                        if($shift){Send-MenuKey 16 42}
                        $pair=$keys[$step.key.TrimStart("+","-").Replace("Shift+","")]
                        if(!$step.key.StartsWith('-')){Send-MenuKey $pair[0] $pair[1]}
                        if(!$step.key.StartsWith('+')){Send-MenuKey $pair[0] $pair[1] $true}
                        if($shift){Send-MenuKey 16 42 $true}
                    }
                    $expected="$($step.active)/$($step.events)"
                    Assert-MenuTitle $expected
                    Save-MenuFrame $index
                    $index++
                }
                break
            }catch{
                # Replay the entire case if the test window lost focus during capture.
                if($trial -eq 3 -or $_.Exception.Message -notmatch 'observed Split/-1/'){throw}
                Write-Warning "Focus lost at case $dark step $index. Replaying all steps."
            }finally{
                if(!$app.HasExited){$app.Kill();$app.WaitForExit()}
                Get-ChildItem -LiteralPath $dir -Filter "pointer-$token.*" -File | Remove-Item
            }
        }
    }
    python reference/menu-split.py
    if($LASTEXITCODE){throw 'Split comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
