param([switch]$Headless)
$ErrorActionPreference='Stop'
. "$PSScriptRoot/../tools/utf8.ps1"
$repo=Split-Path $PSScriptRoot
$dir=Join-Path $repo '.local/encoding'
[void][IO.Directory]::CreateDirectory($dir)
$sample='夜航 ひかり 안녕 😀'
$file=Join-Path $dir '多语菜单.json'
$bad=Join-Path $dir '截断.txt'
@{label=$sample;menu='✓ 保存'}|ConvertTo-Json -Compress|Write-VmUtf8 $file -NoNewline
$bytes=[IO.File]::ReadAllBytes($file)
if($bytes[0] -ne 123 -or $bytes[-1] -ne 125){throw 'Unexpected BOM or trailing bytes'}
if((Read-VmUtf8 $file -Raw|ConvertFrom-Json).label -cne $sample){throw 'Round trip failed'}
foreach($invalid in @('f0-9f-98','ff-fe-41-00','c0-af','ed-a0-80')){
    [IO.File]::WriteAllBytes($bad,[byte[]]($invalid.Split('-')|ForEach-Object {[Convert]::ToByte($_,16)}))
    $rejected=$false
    try { $null=Read-VmUtf8 $bad -Raw } catch { $rejected=$_.Exception.Message.Contains($bad) }
    if(!$rejected){throw 'Invalid encoding was accepted or lost its source'}
}
$info=[Diagnostics.ProcessStartInfo]::new('node')
$info.UseShellExecute=$false
$info.CreateNoWindow=$true
$info.RedirectStandardInput=$true
$info.RedirectStandardOutput=$true
$info.StandardInputEncoding=[Text.UTF8Encoding]::new($false,$true)
$info.StandardOutputEncoding=[Text.UTF8Encoding]::new($false,$true)
$info.WorkingDirectory=$repo
$info.ArgumentList.Add('-e')
$info.ArgumentList.Add("const codec=require('./tools/utf8.cjs');(async()=>{for await(const line of codec.lines(process.stdin))console.log(line)})()")
$child=[Diagnostics.Process]::Start($info)
try {
    $child.StandardInput.WriteLine($sample)
    $child.StandardInput.WriteLine((Read-VmUtf8 $file -Raw|ConvertFrom-Json).menu)
    $child.StandardInput.Close()
    if(!$child.WaitForExit(5000) -or $child.ExitCode){throw 'UTF-8 pipe failed'}
    if($child.StandardOutput.ReadLine() -cne $sample -or $child.StandardOutput.ReadLine() -cne (Read-VmUtf8 $file -Raw|ConvertFrom-Json).menu){throw 'UTF-8 pipe mismatch'}
    Write-Output 'PowerShell and Node UTF-8 pipe verified'
}finally{
    if(!$child.HasExited){$child.Kill()}
    $child.Dispose()
}
node "$repo/tools/test-utf8.cjs"
if($LASTEXITCODE){throw 'Node UTF-8 verification failed'}
python -I -X utf8 "$repo/tools/test-utf8.py"
if($LASTEXITCODE){throw 'Python UTF-8 verification failed'}
if((Read-VmUtf8 "$dir/python.txt" -Raw) -cne $sample){throw 'Python round trip failed'}
@{label=$sample}|ConvertTo-Json -Compress|Write-VmUtf8 "$dir/preview.json"
if ($Headless) {
    node "$repo/reference/check-encoding.cjs" "$dir/preview.json"
    if ($LASTEXITCODE) { throw 'Hidden Slint UTF-8 check failed' }
} else {
$viewer=if($env:SLINT_VIEWER){$env:SLINT_VIEWER}else{"$repo/.local/bin/slint-viewer.exe"}
& $viewer --edition 1.19 --style fluent --backend winit-skia-software --load-data "$dir/preview.json" --screenshot "$dir/native.png" "$repo/gallery/only-encoding.slint"
if($LASTEXITCODE){throw 'UTF-8 Slint preview failed'}
}
& "$repo/tools/check-encoding.ps1"
