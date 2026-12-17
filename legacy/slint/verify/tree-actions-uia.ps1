param([string]$Dir,[ValidateSet('enabled','disabled','single','multiple','combined')][string]$Mode='enabled',[ValidateSet(0,1)][int]$Rtl=0)
$ErrorActionPreference='Stop'
$FocusOnly=$true
. "$PSScriptRoot/window-input.ps1"
Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes
$env:RUFLUENT_BACKGROUND_TEST='1'
$env:SLINT_BACKEND='winit-skia-software'
$env:SLINT_SCALE_FACTOR='1'
$run="$Mode-$Rtl"
$steps=@('base','Tab','ArrowRight',$(if($Mode -eq 'disabled'){'Enter'}elseif($Rtl){'ArrowLeft'}else{'ArrowRight'}),'Shift+Tab','Tab','ArrowDown','ArrowRight')
$suite='tree-actions'
$style=$Mode
if($Mode -in 'single','multiple'){
    $suite='tree-select'
    $style=[int]($Mode -eq 'single')
    $child=if($Rtl){296}else{84}
    $parent=if($Rtl){320}else{60}
    $steps=@('base','Tab','ArrowRight',"click $child 70",'Space','ArrowDown',"click $parent 36",'Space')
}
if($Mode -eq 'combined'){
    $selector=if($Rtl){320}else{60}
    $steps=@('base','Tab','ArrowRight',$(if($Rtl){'ArrowLeft'}else{'ArrowRight'}),"click $selector 36",'Space','click 170 70','Tab')
}
$steps | Set-Content -LiteralPath "$Dir/steps-$run.txt" -Encoding utf8NoBOM
$app=[Diagnostics.Process]::new()
try {
    $app.StartInfo.FileName=(Resolve-Path "$PSScriptRoot/../.local/text-cargo/debug/tree-lcd.exe").Path
    $app.StartInfo.UseShellExecute=$false
    $app.StartInfo.CreateNoWindow=$true
    foreach($arg in @($Dir,$run,$suite,'0','0',"$Rtl","$style")){ $app.StartInfo.ArgumentList.Add($arg) }
    [void]$app.Start()
    for($i=0;$i -lt $steps.Length;$i++){
        $marker="$Dir/ready-$run-$i"
        $timer=[Diagnostics.Stopwatch]::StartNew()
        while(!(Test-Path -LiteralPath $marker)){
            if($app.HasExited -or $timer.ElapsedMilliseconds -gt 5500){throw "step $i timeout"}
            Start-Sleep -Milliseconds 15
        }
        $app.Refresh()
        $h=$app.MainWindowHandle
        if(!$h){throw "No window"}
        if(!$i){
            [StateInput]::Send($h,134,1,0)
            [StateInput]::Send($h,7,0,0)
        }
        $root=[System.Windows.Automation.AutomationElement]::FromHandle($h)
        $all=[System.Windows.Automation.Condition]::TrueCondition
        $scope=[System.Windows.Automation.TreeScope]::Descendants
        if(!$i){[void]$root.FindAll($scope,$all);Start-Sleep -Milliseconds 250}
        $nodes=$root.FindAll($scope,$all)
        $trace=@(foreach($node in $nodes){
            $n=$node.Current
            $owner=''
            $state=''
            if($n.ControlType -eq [System.Windows.Automation.ControlType]::CheckBox){
                $state=$node.GetCurrentPattern([System.Windows.Automation.TogglePattern]::Pattern).Current.ToggleState.ToString()
            }elseif($n.ControlType -eq [System.Windows.Automation.ControlType]::RadioButton){
                $state=$node.GetCurrentPattern([System.Windows.Automation.SelectionItemPattern]::Pattern).Current.IsSelected.ToString()
            }
            if($n.ControlType.ProgrammaticName -in 'ControlType.Button','ControlType.RadioButton','ControlType.CheckBox'){
                $ancestor=[System.Windows.Automation.TreeWalker]::ControlViewWalker.GetParent($node)
                while($ancestor -and $ancestor.Current.ControlType -ne [System.Windows.Automation.ControlType]::TreeItem){
                    $ancestor=[System.Windows.Automation.TreeWalker]::ControlViewWalker.GetParent($ancestor)
                }
                if($ancestor){$owner=$ancestor.Current.Name}
            }
            [ordered]@{state=$state;owner=$owner;type=$n.ControlType.ProgrammaticName;name=$n.Name;enabled=$n.IsEnabled;focus=$n.HasKeyboardFocus}
        })
        ConvertTo-Json -InputObject $trace | Set-Content -LiteralPath "$Dir/$run-$i.json" -Encoding utf8NoBOM
        Remove-Item -LiteralPath $marker
    }
    if(!$app.WaitForExit(2000) -or $app.ExitCode){throw 'Replay failed'}
} catch {
    $_ | Out-String | Set-Content -LiteralPath "$Dir/error.txt"
    throw
} finally {
    $app.Dispose()
}
