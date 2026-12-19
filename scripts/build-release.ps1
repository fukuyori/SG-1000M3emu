# Builds the standalone player with SAVESYS: build/app/sg1000m3.exe, copied to dist/release with SDL3.dll,
# the licenses and the docs. The executable runs PLAY-ARGUMENT at start: sg1000m3.exe [--sg | --sc | --sms] [--pal] FILE
# -Sign signs the executable with the certificate named by CODESIGN_CERT (scripts/sign.ps1).
[CmdletBinding()]
param([string]$Sigma = 'sigma', [switch]$Sign)
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
. (Join-Path $PSScriptRoot 'sign.ps1')
$signing = if ($Sign) { Get-CodeSignSettings } else { $null }
$sigmaExecutable = (Get-Command $Sigma -ErrorAction Stop).Source
$sigmaDirectory = Split-Path -Parent $sigmaExecutable
$exeName = 'sg1000m3.exe'
$releaseDirectory = Join-Path $projectRoot 'dist\release'
Push-Location $projectRoot
try {
    if (Test-Path -LiteralPath $releaseDirectory) { Remove-Item -LiteralPath $releaseDirectory -Recurse -Force }
    New-Item -ItemType Directory -Force -Path $releaseDirectory, 'build\app' | Out-Null
    $built = "build/app/$exeName"
    if (Test-Path -LiteralPath $built) { Remove-Item -LiteralPath $built -Force }
    & $sigmaExecutable -e "INCLUDE emu/sega/play.fs ALSO SEGA ' PLAY-ARGUMENT APP-ENTRY! PREVIOUS SAVESYS $built BYE"
    if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $built)) { throw 'SAVESYS failed.' }
    Copy-Item -LiteralPath $built -Destination $releaseDirectory -Force
    foreach ($name in @('README.md', 'LICENSE')) { Copy-Item -LiteralPath $name -Destination $releaseDirectory -Force }
    New-Item -ItemType Directory -Force -Path (Join-Path $releaseDirectory 'docs') | Out-Null
    Copy-Item -LiteralPath 'docs\emu' -Destination (Join-Path $releaseDirectory 'docs') -Recurse -Force
    # The executable holds the Sigma runtime: its license and notices go with it
    $licenses = Join-Path $releaseDirectory 'licenses'
    New-Item -ItemType Directory -Force -Path $licenses | Out-Null
    Copy-Item -LiteralPath 'LICENSES\emu2413.txt' -Destination (Join-Path $licenses 'emu2413.txt') -Force
    Copy-Item -LiteralPath (Join-Path $sigmaDirectory 'LICENSE') -Destination (Join-Path $licenses 'sigma-MIT.txt') -Force
    Copy-Item -LiteralPath (Join-Path $sigmaDirectory 'THIRD_PARTY_NOTICES.md') -Destination (Join-Path $licenses 'sigma-THIRD_PARTY_NOTICES.md') -Force
    # The window and the sound need SDL3.dll beside the executable
    $sdl = Join-Path $sigmaDirectory 'SDL3.dll'
    if (-not (Test-Path -LiteralPath $sdl)) { throw "SDL3.dll was not found beside $sigmaExecutable." }
    Copy-Item -LiteralPath $sdl -Destination $releaseDirectory -Force
    Copy-Item -LiteralPath (Join-Path $sigmaDirectory 'SDL3-LICENSE.txt') -Destination (Join-Path $licenses 'SDL3.txt') -Force
    $exe = Join-Path $releaseDirectory $exeName
    if ($Sign) { Invoke-CodeSign $exe $signing }
    & $exe --help
    if ($LASTEXITCODE -ne 0) { throw 'Standalone --help failed.' }
} finally { Pop-Location }
Write-Output (Join-Path $releaseDirectory $exeName)
