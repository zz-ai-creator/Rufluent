Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes
$FocusOnly=$true
. "$PSScriptRoot/window-input.ps1"
function Read-TreeSelection($app,$case,$step,$index,$h){
    $report=@()
    if($index -eq 0){
        # Mirror the replay's synthetic WindowActiveChanged at the Winit layer.
        # Send only to this fixture. Never move desktop focus.
        [StateInput]::Send($h,134,1,0)
        [StateInput]::Send($h,7,0,0)
    }
    $root=[System.Windows.Automation.AutomationElement]::FromHandle($h)
    $scope=[System.Windows.Automation.TreeScope]::Descendants
    $all=[System.Windows.Automation.Condition]::TrueCondition
    if($index -eq 0){[void]$root.FindAll($scope,$all);Start-Sleep -Milliseconds 180}
    $nodes=$root.FindAll($scope,$all)
    $tree=@($nodes|Where-Object {$_.Current.ControlType -eq [System.Windows.Automation.ControlType]::Tree})
    $items=@($nodes|Where-Object {$_.Current.ControlType -eq [System.Windows.Automation.ControlType]::TreeItem})
    $checks=@($nodes|Where-Object {$_.Current.ControlType -eq [System.Windows.Automation.ControlType]::CheckBox})
    if(!$case.single -and $checks.Count -ne $items.Count){throw "Checkbox count $($checks.Count) for $($items.Count) rows"}
    if($tree.Count -ne 1 -or $tree[0].Current.Name -ne 'Project'){throw 'Missing tree'}
    if(($items.Current.Name -join '-') -cne $step.names){throw "Wrong rows at $index"}
    if($step.focus -ge 0 -and !($nodes.Current.HasKeyboardFocus -contains $true)){
        throw "No UIA focus at step $index"
    }
    $probe=[Diagnostics.Process]::new()
    try{
        $probe.StartInfo.FileName=(Resolve-Path .local/text-cargo/debug/tree-lcd.exe).Path
        $probe.StartInfo.UseShellExecute=$false
        $probe.StartInfo.CreateNoWindow=$true
        $probe.StartInfo.RedirectStandardOutput=$true
        $probe.StartInfo.StandardOutputEncoding=[Text.Encoding]::UTF8
        $probe.StartInfo.Arguments="--describe $($h.ToInt64())"
        if(!$probe.Start()){throw 'Cannot start UIA probe'}
        if(!$probe.WaitForExit(2500)){$probe.Kill();$probe.WaitForExit();throw 'UIA probe timed out'}
        $descriptions=@($probe.StandardOutput.ReadToEnd().TrimEnd() -split '\r?\n')
        if($probe.ExitCode){throw 'UIA probe failed'}
    }finally{$probe.Dispose()}
    if( $descriptions.Count -ne $items.Count){throw 'UIA description count mismatch'}
    $open=@()
    $bits=''
    for($j=0;$j -lt $items.Count;$j++){
        $item=$items[$j]
        $c=$item.Current
        if($c.HasKeyboardFocus -ne ($step.focus -eq $j)){$app.Refresh();throw "Wrong focus at $index row $j $($app.MainWindowTitle) $($nodes.Current.HasKeyboardFocus)"}
        $expanded=$false
        $expand=$null
        if($item.TryGetCurrentPattern([System.Windows.Automation.ExpandCollapsePattern]::Pattern,[ref]$expand)){
            if($expand.Current.ExpandCollapseState -eq 'Expanded'){$open+=$c.Name;$expanded=$true}
        }elseif($c.Name -in 'Studio','Files'){throw 'Branch missing expand pattern'}
        $selected=$item.GetCurrentPattern([System.Windows.Automation.SelectionItemPattern]::Pattern).Current.IsSelected
        $name,$description=$descriptions[$j].Split('|',2)
        if($name -cne $c.Name){throw 'UIA row order mismatch'}
        $toggle=$null
        $bit=[string][int]$selected
        if(!$case.single){
            $check=$checks[$j]
            if($check.Current.Name -cne $c.Name){throw "Wrong checkbox at row $j"}
            $toggle=[string]$check.GetCurrentPattern([System.Windows.Automation.TogglePattern]::Pattern).Current.ToggleState
            $bit=switch($toggle){'On'{'1'} 'Off'{'0'} 'Indeterminate'{'m'} default{throw "Unknown toggle $toggle"}}
            if(($bit -eq '1') -ne $selected){throw "Selection mismatch at row $j"}
        }
        if(($bit -eq 'm') -ne ($description -eq 'partially checked')){throw "Wrong description at row $j"}
        $bits+=$bit
        $report+=[pscustomobject]@{Case=$case.id;Step=$index;Name=$c.Name;Focus=$c.HasKeyboardFocus;Selected=$selected;Toggle=$toggle;Expanded=$expanded;Description=$description}
    }
    if(($open -join '-') -ne $step.open -or $bits -ne $step.state){
        throw "Case $($case.id) step $index expected $($step.open) $($step.state) got $open $bits"
    }
    return $report
}
