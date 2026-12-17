param([switch]$Replay)
$ErrorActionPreference='Stop'
Push-Location "$PSScriptRoot/.."
try {
    if (!$Replay) {
        node reference/nav-motion.cjs
        if ($LASTEXITCODE) { throw 'React Nav motion failed' }
    }
    node reference/nav-motion-input.cjs
    if ($LASTEXITCODE) { throw 'Slint Nav motion failed' }
} finally { Pop-Location }
