param([ValidatePattern('^[a-zA-Z0-9-]+$')][string]$Variant='current')
$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
try{
    $clock=[Diagnostics.Stopwatch]::StartNew()
    foreach($n in 100,1000,5000){
        foreach($mode in 'auto','hint'){
            if($clock.Elapsed.TotalSeconds -gt 230){throw 'Round time budget exceeded'}
            node --expose-gc reference/grid-cost.cjs $Variant $n $mode
            if($LASTEXITCODE){throw "Failed $n $mode"}
        }
    }
    foreach($mode in 'persistent','assign'){
        if($clock.Elapsed.TotalSeconds -gt 230){throw 'Round time budget exceeded'}
        node --expose-gc reference/grid-virtual.cjs $mode
        if($LASTEXITCODE){throw "Virtual grid failed $mode"}
    }
}finally{Pop-Location}
