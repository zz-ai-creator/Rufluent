param([switch]$Replay)
$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
try {
    foreach($mode in 'controlled','automatic'){
        $flags=@('--appearance')
        if($mode -eq 'automatic'){$flags+='--automatic'}
        if(!$Replay){
            node reference/toolbar-motion.cjs @flags
            if($LASTEXITCODE){throw "React $mode toolbar motion capture failed"}
        }
        node reference/toolbar-motion-input.cjs @flags
        if($LASTEXITCODE){throw "Slint $mode toolbar motion replay failed"}
    }
}finally{Pop-Location}
