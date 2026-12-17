$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
try {
    New-Item -ItemType Directory -Path .local -Force | Out-Null
    rustc --edition 2021 verify/counter-host.rs -o .local/counter-host.exe
    if($LASTEXITCODE){throw 'Counter host build failed'}
    node reference/counter-precision.cjs
    if($LASTEXITCODE){throw 'Counter precision comparison failed'}
} finally { Pop-Location }
