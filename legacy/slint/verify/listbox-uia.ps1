
. "$PSScriptRoot/../tools/utf8.ps1"
$ErrorActionPreference='Stop'
Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes
$FocusOnly=$true
. "$PSScriptRoot/window-input.ps1"
$repo=Split-Path $PSScriptRoot
$viewer=if($env:SLINT_VIEWER){$env:SLINT_VIEWER}else{"$repo/.local/bin/slint-viewer.exe"}
$dir="$repo/.local/listbox-uia"
New-Item -ItemType Directory -Force -Path $dir|Out-Null
$report=@()
foreach($multi in $false,$true){
    @{multi=$multi;grouped=$true}|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
    $app=Start-Process $viewer -WindowStyle Hidden -WorkingDirectory $repo -ArgumentList '--edition 1.19 --style fluent --backend winit-skia-software --load-data .local/listbox-uia/state.json gallery/only-listbox.slint' -PassThru
    try{
        Start-Sleep -Milliseconds 600
        $app.Refresh()
        $h=$app.MainWindowHandle
        $root=[System.Windows.Automation.AutomationElement]::FromHandle($h)
        $scope=[System.Windows.Automation.TreeScope]::Descendants
        $all=[System.Windows.Automation.Condition]::TrueCondition
        [void]$root.FindAll($scope,$all)
        $index=0
        foreach($key in @(@(0,0),@(9,15),@(35,335),@(32,57))){
            if($key[0]){
                $data=($key[1] -shl 16) -bor 1
                [StateInput]::Send($h,256,$key[0],$data)
                [StateInput]::Send($h,257,$key[0],($data -bor -1073741824))
            }
            Start-Sleep -Milliseconds 300
            $nodes=$root.FindAll($scope,$all)
            $list=@($nodes|Where-Object {$_.Current.ControlType -eq [System.Windows.Automation.ControlType]::List})
            if($list.Count -ne 1 -or $list[0].Current.Name -ne 'Files'){throw 'Missing Files list'}
            $items=@($nodes|Where-Object {$_.Current.ControlType -eq [System.Windows.Automation.ControlType]::ListItem})
            if(($items.Current.Name -join ',') -ne 'Design,Assets,Export,Review,Publish'){throw 'Unexpected UIA items'}
            $bits=''
            foreach($item in $items){
                $c=$item.Current
                if($c.IsEnabled -eq ($c.Name -eq 'Assets')){throw "Wrong enabled state $($c.Name)"}
                $selected=$null
                if($c.IsEnabled){
                    $selected=$item.GetCurrentPattern([System.Windows.Automation.SelectionItemPattern]::Pattern).Current.IsSelected
                }
                $expectedFocus=if($index -eq 0){''}elseif($index -ge 2){'Publish'}elseif($multi){'Design'}else{'Export'}
                if($c.HasKeyboardFocus -ne ($c.Name -eq $expectedFocus)){throw "Wrong focus $($c.Name)"}
                $bits+=if($null -eq $selected){'-'}else{[int]$selected}
                $report+=[pscustomobject]@{Multi=$multi;Step=$index;Name=$c.Name;Enabled=$c.IsEnabled;Selected=$selected;Focused=$c.HasKeyboardFocus}
            }
            $expected=if($index -lt 3){'0-100'}elseif($multi){'0-101'}else{'0-001'}
            if($bits -ne $expected){throw "Expected $expected got $bits"}
            $index++
        }
    }finally{if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
}
$report|Export-Csv "$dir/readback.csv" -NoTypeInformation
$report|Where-Object Focused|Format-Table
"UIA verified $($report.Count) list item observations"
