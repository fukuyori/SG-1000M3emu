# Shared signing helper. Dot-source from build scripts.
function Get-CodeSignTool {
    $tool = Get-Command signtool.exe -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($tool) { return $tool.Source }
    $kitsRoot = Join-Path ${env:ProgramFiles(x86)} 'Windows Kits\10\bin'
    $path = Get-ChildItem -LiteralPath $kitsRoot -Filter signtool.exe -Recurse -File -ErrorAction SilentlyContinue |
        Where-Object { $_.DirectoryName -match '\\x64$' } |
        Sort-Object FullName -Descending | Select-Object -First 1 -ExpandProperty FullName
    if (-not $path) { throw 'signtool.exe was not found in PATH or the Windows SDK.' }
    return $path
}
function Get-CodeSignSettings {
    if ([string]::IsNullOrWhiteSpace($env:CODESIGN_CERT)) { throw 'Set CODESIGN_CERT to the certificate subject.' }
    $timestamp = if ($env:CODESIGN_TIMESTAMP_URL) { $env:CODESIGN_TIMESTAMP_URL } else { 'http://timestamp.digicert.com' }
    if ($env:CODESIGN_CERT.Contains('"') -or $timestamp -match '[\s"]') { throw 'Invalid signing settings.' }
    return @{ Tool = Get-CodeSignTool; Subject = $env:CODESIGN_CERT; Timestamp = $timestamp }
}
function Invoke-CodeSign([string]$Path, [hashtable]$Settings) {
    & $Settings.Tool sign /n $Settings.Subject /fd SHA256 /tr $Settings.Timestamp /td SHA256 $Path
    if ($LASTEXITCODE -ne 0) { throw "Signing failed: $Path" }
    & $Settings.Tool verify /pa $Path
    if ($LASTEXITCODE -ne 0) { throw "Signature verification failed: $Path" }
}
