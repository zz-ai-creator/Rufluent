$ErrorActionPreference='Stop'
node "$PSScriptRoot/../reference/nav-edge.cjs"
if($LASTEXITCODE){throw 'Drawer edge reference failed'}
& "$PSScriptRoot/native-replay.ps1" -Suite nav-edge
