$ErrorActionPreference='Stop'
node "$PSScriptRoot/../reference/tree-select.cjs"
if($LASTEXITCODE){throw 'Tree reference failed'}
& "$PSScriptRoot/native-replay.ps1" -Suite tree-select
