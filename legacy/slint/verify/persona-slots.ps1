param([string]$Viewer=$env:SLINT_VIEWER)
$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot
if(!$Viewer){$Viewer="$repo/.local/bin/slint-viewer.exe"}
$FocusOnly=$true
. "$PSScriptRoot/window-input.ps1"
function Assert-PersonaState([string]$Expected){
    foreach($attempt in 1..80){
        Start-Sleep -Milliseconds 25
        $app.Refresh()
        if($app.HasExited){throw 'Persona viewer stopped'}
        if($app.MainWindowTitle -eq "Persona/$Expected"){return}
    }
    throw "Expected Persona/$Expected, observed $($app.MainWindowTitle)"
}
function Send-PersonaKey([int]$Key,[int]$Scan){
    $code=($Scan -shl 16) -bor 1
    [StateInput]::Send($app.MainWindowHandle,256,$Key,$code)
    [StateInput]::Send($app.MainWindowHandle,257,$Key,($code -bor -1073741824))
}
node "$repo/reference/persona-slots.cjs"
if($LASTEXITCODE){throw 'Persona reference mismatch'}
$app=Start-Process $Viewer -WindowStyle Hidden -WorkingDirectory $repo -ArgumentList '--edition 1.19 --style fluent --backend winit-skia-software gallery/only-persona-slots.slint' -PassThru
try {
    Assert-PersonaState '0/none'
    Send-PersonaKey 9 15
    Assert-PersonaState '0/profile'
    Send-PersonaKey 13 28
    Assert-PersonaState '1/profile'
    Send-PersonaKey 9 15
    Assert-PersonaState '1/contact'
    Send-PersonaKey 32 57
    Assert-PersonaState '2/contact'
    'Persona links passed Tab, Enter and Space'
} finally {
    if(!$app.HasExited){$app.Kill();$app.WaitForExit()}
}
