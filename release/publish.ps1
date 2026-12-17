param([switch]$Publish)
$ErrorActionPreference = 'Stop'
Push-Location "$PSScriptRoot/.."
try {
    cargo test --locked
    if ($LASTEXITCODE) { throw 'Tests failed' }
    cargo publish --locked --dry-run --registry crates-io
    if ($LASTEXITCODE) { throw 'Dry run failed' }
    if ($Publish) {
        cargo publish --locked --registry crates-io
        if ($LASTEXITCODE) { throw 'Publish failed' }
    }
} finally {
    Pop-Location
}
