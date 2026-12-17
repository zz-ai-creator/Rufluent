param([switch]$Replay)
$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
try {
    if(!$Replay){
        node reference/toolbar-motion.cjs
        if($LASTEXITCODE){throw 'Toolbar transition capture failed'}
        node reference/toolbar-reverse.cjs
        if($LASTEXITCODE){throw 'Toolbar reversal capture failed'}
    }
    node reference/toolbar-motion-input.cjs
    if($LASTEXITCODE){throw 'Toolbar transition mismatch'}
    node reference/toolbar-motion-input.cjs --reverse
    if($LASTEXITCODE){throw 'Toolbar reversal mismatch'}
}finally{Pop-Location}
