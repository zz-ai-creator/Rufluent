. "$PSScriptRoot/../tools/utf8.ps1"
$ErrorActionPreference='Stop'
Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes
$FocusOnly=$true
. "$PSScriptRoot/window-input.ps1"
$repo=Split-Path $PSScriptRoot
$viewer=if($env:SLINT_VIEWER){$env:SLINT_VIEWER}else{"$repo/.local/bin/slint-viewer.exe"}
$dir="$repo/.local/spinner"
node "$repo/reference/spinner-delay.cjs"
if($LASTEXITCODE){throw 'React delay baseline failed'}
$expected=Read-VmUtf8 "$dir/delay.json" -Raw|ConvertFrom-Json
$app=Start-Process $viewer -WindowStyle Hidden -WorkingDirectory $repo -ArgumentList "--edition 1.19 --style fluent --backend winit-skia-software verify/spinner-delay.slint" -PassThru -RedirectStandardError "$dir/delay.log"
try{
    foreach($attempt in 1..60){
        Start-Sleep -Milliseconds 50
        $app.Refresh()
        if($app.HasExited){$app.WaitForExit();throw (Read-VmUtf8 "$dir/delay.log" -Raw)}
        if($app.MainWindowHandle -ne [IntPtr]::Zero){break}
    }
    Start-Sleep -Milliseconds 600
    $app.Refresh()
    $h=$app.MainWindowHandle
    if($h -eq [IntPtr]::Zero){throw 'No Spinner viewer window'}
    $root=[System.Windows.Automation.AutomationElement]::FromHandle($h)
    $scope=[System.Windows.Automation.TreeScope]::Descendants
    $all=[System.Windows.Automation.Condition]::TrueCondition
    foreach($frame in $expected){
        if($frame.step){
            $data=(57 -shl 16) -bor 1
            [StateInput]::Send($h,256,32,$data)
            [StateInput]::Send($h,257,32,($data -bor -1073741824))
        }
        $state=if($frame.visible){'shown'}else{'hidden'}
        $title="Delay/$($frame.step)/$state"
        foreach($attempt in 1..30){
            Start-Sleep -Milliseconds 60
            $app.Refresh()
            $nodes=$root.FindAll($scope,$all)
            if($app.MainWindowTitle -eq $title -and $nodes.Count -eq 1 -and
               $nodes[0].Current.ControlType -eq [System.Windows.Automation.ControlType]::ProgressBar -and
               $nodes[0].Current.Name -ceq $frame.name){break}
        }
        if($app.MainWindowTitle -ne $title -or $nodes.Count -ne 1 -or
           $nodes[0].Current.ControlType -ne [System.Windows.Automation.ControlType]::ProgressBar -or
           $nodes[0].Current.Name -cne $frame.name){
            throw "Expected $title $($frame.name), got $($app.MainWindowTitle) $($nodes.Count) $($nodes.Current.Name)"
        }
        "$title $($frame.name)"
    }
}finally{if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
