param([switch]$Search)
$mode=if($Search){"--search"}else{""}
$ErrorActionPreference='Stop'
node "$PSScriptRoot/../reference/tree.cjs" $mode
if($LASTEXITCODE){throw 'Tree reference failed'}
& "$PSScriptRoot/native-replay.ps1" -Suite $(if($Search){'tree-search'}else{'tree'})
