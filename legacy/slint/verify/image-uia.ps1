param([switch]$Avatar)
. "$PSScriptRoot/../tools/utf8.ps1"
$ErrorActionPreference='Stop'
Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes
$FocusOnly=$true
. "$PSScriptRoot/window-input.ps1"
$repo=Split-Path $PSScriptRoot
$viewer=if($env:SLINT_VIEWER){$env:SLINT_VIEWER}else{"$repo/.local/bin/slint-viewer.exe"}
$kind=if($Avatar){'avatar'}else{'image'}
$flags=@()
if($Avatar){$flags+='--avatar'}
$dir="$repo/.local/$kind-uia"
node "$repo/reference/image-uia.cjs" @flags
if($LASTEXITCODE){throw 'Chrome image accessibility baseline failed'}
$expected=Read-VmUtf8 "$dir/react.json" -Raw|ConvertFrom-Json
$bounds=Read-VmUtf8 "$dir/bounds.json" -Raw|ConvertFrom-Json
$app=Start-Process $viewer -WindowStyle Hidden -WorkingDirectory $repo -ArgumentList "--edition 1.19 --style fluent --backend winit-skia-software verify/$kind-uia.slint" -PassThru -RedirectStandardError "$dir/view.log"
try{
    foreach($attempt in 1..60){
        Start-Sleep -Milliseconds 50
        $app.Refresh()
        if($app.HasExited){throw (Read-VmUtf8 "$dir/view.log" -Raw)}
        if($app.MainWindowHandle -ne [IntPtr]::Zero){break}
    }
    Start-Sleep -Milliseconds 600
    $app.Refresh()
    $h=$app.MainWindowHandle
    if($h -eq [IntPtr]::Zero){throw 'No image viewer window'}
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
            $images=@($nodes|Where-Object {$_.Current.ControlType -eq [System.Windows.Automation.ControlType]::Image})
            $names=@($images|ForEach-Object {$_.Current.Name})
            if($names.Count -eq $expected[$phase].Count -and ($names -join '|') -ceq ($expected[$phase] -join '|')){break}
        }
        if(@($nodes|Where-Object {$_.Current.ControlType -eq [System.Windows.Automation.ControlType]::Text}).Count){throw 'Unexpected standalone text node'}
        if(($names -join '|') -cne ($expected[$phase] -join '|')){throw "Phase $phase UIA got [$names], expected [$($expected[$phase])]"}
        $index=0
        $origin=$images[0].Current.BoundingRectangle
        $ratio=$origin.Width/$bounds[$phase][0].width
        foreach($image in $images){
            $c=$image.Current
            if($c.IsKeyboardFocusable -or $c.BoundingRectangle.IsEmpty){throw "Unexpected image focus or bounds $($c.Name)"}
            $parent=[System.Windows.Automation.TreeWalker]::RawViewWalker.GetParent($image)
            $parentIndex=-1
            while($null -ne $parent -and !$parent.Equals($root)){
                if($parent.Current.ControlType -eq [System.Windows.Automation.ControlType]::Image){
                    $parentIndex=[array]::IndexOf($images,$parent)
                    if($parentIndex -lt 0){throw 'Missing UIA ancestor'}
                    break
                }
                $parent=[System.Windows.Automation.TreeWalker]::RawViewWalker.GetParent($parent)
            }
            $box=$c.BoundingRectangle
            $target=$bounds[$phase][$index]
            if($parentIndex -ne $target.parent){throw "Phase $phase image $index $($c.Name) parent $parentIndex expected $($target.parent)"}
            if($ratio -le 0 -or [Math]::Abs($box.Width-$target.width*$ratio) -gt 1 -or
               [Math]::Abs($box.Height-$target.height*$ratio) -gt 1 -or
               [Math]::Abs($box.Left-$origin.Left-($target.left-$bounds[$phase][0].left)*$ratio) -gt 1 -or
               [Math]::Abs($box.Top-$origin.Top-($target.top-$bounds[$phase][0].top)*$ratio) -gt 1){
                throw "Phase $phase $index incorrect bounds for $($c.Name) $box expected $target origin $origin"
            }
            $index++
            $report+=[pscustomobject]@{Phase=$phase;Index=$index-1;Parent=$parentIndex;Name=$c.Name;Bounds=$c.BoundingRectangle.ToString()}
        }
    }
    $report|Export-Csv "$dir/readback.csv" -NoTypeInformation
    "Verified $($report.Count) image observations in $($expected.Count) accessibility trees"
}finally{if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
