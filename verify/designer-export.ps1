
. "$PSScriptRoot/../tools/utf8.ps1"
$ErrorActionPreference='Stop'
$FocusOnly=$true
. "$PSScriptRoot/window-input.ps1"
if(!('VmDpi' -as [type])){
    Add-Type -Path "$PSScriptRoot/dpi.cs" -ReferencedAssemblies System.Drawing.Common,System.Drawing.Primitives,System.Private.Windows.Core,System.Private.Windows.GdiPlus,System.Threading.Thread
}
$old=$env:SLINT_SCALE_FACTOR
Push-Location (Split-Path $PSScriptRoot)
try{
    $env:SLINT_SCALE_FACTOR='1'
    node reference/designer.cjs --test
    if($LASTEXITCODE){throw 'Theme export model failed'}
    foreach($mode in 'default','custom-dark'){
    $launch=@('reference/designer.cjs','--export-panel')
    if($mode -eq 'custom-dark'){$launch+='--custom-dark'}
    $app=Start-Process node -ArgumentList $launch -WindowStyle Hidden -PassThru -RedirectStandardError "$pwd/.local/designer.log"
    foreach($attempt in 1..60){
        Start-Sleep -Milliseconds 130
        $app.Refresh()
        if($app.MainWindowTitle -like "*Theme Designer*"){break}
        if($app.HasExited){throw (Read-VmUtf8 .local/designer.log -Raw)}
    }
    $h=$app.MainWindowHandle; Write-Output $app.MainWindowTitle
    if(!$h){throw 'No designer window'}
    foreach($x in 0,813,928,1066){
        if($x){
            $y=if($x -eq 1066){28}else{164}
            Send-Pointer 512 $x $y
            Send-Pointer 513 $x $y 1
            Send-Pointer 514 $x $y
        }
        Start-Sleep -Milliseconds 600
        Send-Pointer 512 4 4
        Start-Sleep -Milliseconds 250
        $file="$pwd/.local/designer-$mode-$x.png"
        $result=[VmDpi]::Save($h,$file,$false,$true,$true)
        if($result -eq 'pending'){throw 'No screenshot'}
        $image=[Drawing.Bitmap]::new($file)
        try{
            if($image.Width -ne 1096 -or $image.Height -ne 760){throw 'Unexpected scale'}
            $tab=if($x -eq 0){740}else{$x}
            $blue=$image.GetPixel($tab,182)
            if($x -ne 1066){
                if($blue.B-$blue.R -lt 80){throw "Missing active tab at $tab"}
                if($image.GetPixel(720,640).B-$image.GetPixel(720,640).R -lt 80){throw 'Missing copy button'}
                if($image.GetPixel(720,690).B-$image.GetPixel(720,690).R -gt 80){throw 'Overflowing button'}
            }elseif($image.GetPixel(720,640).B-$image.GetPixel(720,640).R -gt 80){throw 'Panel not dismissed'}
        }finally{$image.Dispose()}
    }
    if(!$app.HasExited){$app.Kill();$app.WaitForExit()}
    }
    python reference/designer-isolation.py
    if($LASTEXITCODE){throw 'Unexpected theme inheritance'}
}finally{
    if($app -and !$app.HasExited){$app.Kill();$app.WaitForExit()}
    $env:SLINT_SCALE_FACTOR=$old
    Pop-Location
}
