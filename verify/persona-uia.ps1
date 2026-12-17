. "$PSScriptRoot/../tools/utf8.ps1"
$ErrorActionPreference='Stop'
Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes
$FocusOnly=$true
. "$PSScriptRoot/window-input.ps1"
$repo=Split-Path $PSScriptRoot
$viewer=if($env:SLINT_VIEWER){$env:SLINT_VIEWER}else{"$repo/.local/bin/slint-viewer.exe"}
$dir="$repo/.local/persona-uia"
node "$repo/reference/persona-uia.cjs"
if($LASTEXITCODE){throw 'Persona reference failed'}
$expected=Read-VmUtf8 "$dir/react.json" -Raw|ConvertFrom-Json
$app=Start-Process $viewer -WindowStyle Hidden -WorkingDirectory $repo -ArgumentList "--edition 1.19 --style fluent --backend winit-skia-software verify/persona-uia.slint" -PassThru -RedirectStandardError "$dir/view.log"
try{
    foreach($attempt in 1..60){
        Start-Sleep -Milliseconds 50
        $app.Refresh()
        if($app.HasExited){$app.WaitForExit();throw (Read-VmUtf8 "$dir/view.log" -Raw)}
        if($app.MainWindowHandle -ne [IntPtr]::Zero){break}
    }
    Start-Sleep -Milliseconds 600
    $app.Refresh()
    $h=$app.MainWindowHandle
    if($h -eq [IntPtr]::Zero){throw 'No Persona viewer window'}
    $root=[System.Windows.Automation.AutomationElement]::FromHandle($h)
    $scope=[System.Windows.Automation.TreeScope]::Descendants
    $all=[System.Windows.Automation.Condition]::TrueCondition
    $report=@()
    foreach($phase in 0..($expected.Count-1)){
        if($phase){
            $data=(57 -shl 16) -bor 1
            [StateInput]::Send($h,256,32,$data)
            [StateInput]::Send($h,257,32,($data -bor -1073741824))
        }
        foreach($attempt in 1..25){
            Start-Sleep -Milliseconds 80
            $nodes=$root.FindAll($scope,$all)
            $actual=@(foreach($node in $nodes){
                $c=$node.Current
                switch($c.ControlType.ProgrammaticName){
                    'ControlType.Image' {"image:$($c.Name)"}
                    'ControlType.Text' {"StaticText:$($c.Name)"}
                    'ControlType.Group' {"group:$($c.Name)"}
                    default {"$($c.ControlType.ProgrammaticName):$($c.Name)"}
                }
            })
            if(($actual -join '|') -ceq ($expected[$phase] -join '|')){break}
        }
        if(($actual -join '|') -cne ($expected[$phase] -join '|')){throw "Phase $phase got $($actual -join '|')"}
        $report+=,$actual
    }
    $report|ConvertTo-Json -Depth 5|Write-VmUtf8 "$dir/native.json"
    "Verified $($report.Count) Persona trees"
}finally{if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
