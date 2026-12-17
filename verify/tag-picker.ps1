param([switch]$Scroll)
$mode=if($Scroll){'--scroll'}else{''}
$ErrorActionPreference='Stop'
node "$PSScriptRoot/../reference/tag-picker.cjs" $mode
if($LASTEXITCODE){throw 'React picker failed'}
& "$PSScriptRoot/native-replay.ps1" -Suite $(if($Scroll){'tag-picker-scroll'}else{'tag-picker'})
