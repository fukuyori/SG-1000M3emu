# One-file entry point for Inno Setup's certsign command.
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [ValidateNotNullOrEmpty()]
    [string]$Path
)

$ErrorActionPreference = 'Stop'
try {
    $target = Get-Item -LiteralPath $Path -Force -ErrorAction Stop
    if ($target -isnot [System.IO.FileInfo]) {
        throw "Signing target is not a file: $Path"
    }
    . (Join-Path $PSScriptRoot 'sign.ps1')
    $settings = Get-CodeSignSettings
    Invoke-CodeSign -Path $target.FullName -Settings $settings
    exit 0
} catch {
    [Console]::Error.WriteLine($_.Exception.Message)
    exit 1
}
