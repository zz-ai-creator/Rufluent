param([switch]$Replay,[switch]$Viewer)
. "$PSScriptRoot/../tools/utf8.ps1"
$ErrorActionPreference='Stop'
$FocusOnly=$true
. "$PSScriptRoot/window-input.ps1"
$repo=Split-Path $PSScriptRoot
$viewerPath=if($env:SLINT_VIEWER){$env:SLINT_VIEWER}else{"$repo/.local/bin/slint-viewer.exe"}
$old=$env:SLINT_SCALE_FACTOR
function Send-DrawerKey($key,$scan,$up=$false) {
    $code=($scan -shl 16) -bor 1
    if($up){[StateInput]::Send($h,257,$key,($code -bor -1073741824))}
    else{[StateInput]::Send($h,256,$key,$code)}
}
function Assert-DrawerTitle($prefix) {
    foreach($n in 1..25){
        Start-Sleep -Milliseconds 20
        $app.Refresh()
        if($app.HasExited){throw "Viewer exited $($app.ExitCode)"}
        if($app.MainWindowTitle -ceq "Drawer/$prefix"){return}
    }
    throw "Expected Drawer/$prefix observed $($app.MainWindowTitle)"
}
try {
    Push-Location $repo
    $env:SLINT_SCALE_FACTOR='1'
    if(!$Replay){
        node reference/drawer-focus.cjs
        if($LASTEXITCODE){throw 'React drawer failed'}
    }
    if(!$Viewer){
        node reference/drawer-focus-input.cjs
        if($LASTEXITCODE){throw 'Drawer keyboard regression failed'}
        return
    }
    $dir="$repo/.local/drawer-focus"
    $trace=[Collections.Generic.List[object]]::new()
    foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
        $caseId=$case.id
        @{compact=$case.compact;footerless=$case.footerless;rtl=$case.rtl}|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
        $app=Start-Process $viewerPath -WindowStyle Hidden -WorkingDirectory $repo -ArgumentList "--edition 1.19 --style fluent --backend winit-skia-software --load-data .local/drawer-focus/state.json gallery/only-drawer-focus.slint" -PassThru
        try{
            foreach($attempt in 1..100){
                $app.Refresh()
                if($app.HasExited){throw "Drawer viewer exited before opening case $caseId"}
                if($app.MainWindowHandle -and $app.MainWindowTitle){break}
                Start-Sleep -Milliseconds 25
            }
            Assert-DrawerTitle "/"
            $h=$app.MainWindowHandle
            $keys=@{Escape=@(27,1);Tab=@(9,15);Enter=@(13,28)}
            foreach($step in $case.steps){
                $shift=$step.key -eq "Shift+Tab"
                $key=$keys[$step.key.Replace('Shift+','')]
                if($shift){Send-DrawerKey 16 42}
                Send-DrawerKey $key[0] $key[1]
                Send-DrawerKey $key[0] $key[1] $true
                if($shift){Send-DrawerKey 16 42 $true}
                Assert-DrawerTitle "$($step.focus)/$($step.events)"
                $actual=$app.MainWindowTitle.Split('/')
                $trace.Add([pscustomobject]@{CaseId=$caseId;RTL=$case.rtl;Compact=$case.compact;Footerless=$case.footerless;Key=$step.key;ReactFocus=$step.focus;SlintFocus=$actual[1];ReactEvents=$step.events;SlintEvents=$actual[2]})
                if($step.key -in 'Escape','Enter'){Start-Sleep -Milliseconds 300}
            }
            Write-Output "Passed case $caseId, $($case.steps.Count) focus checks"
        }finally{[StateInput]::Restore();if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
    }
    $trace|Export-Csv "$dir/focus.csv" -NoTypeInformation
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
