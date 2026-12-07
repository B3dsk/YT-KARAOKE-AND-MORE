[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$File,
    [Parameter(Mandatory)][ValidatePattern('^[0-9A-Fa-f]{64}$')][string]$ExpectedSha256,
    [Parameter(Mandatory)][ValidatePattern('^[0-9A-Fa-f]{40}$')][string]$SignerThumbprint,
    [Parameter(Mandatory)][uri]$TimestampServer
)
$ErrorActionPreference = 'Stop'
if ($TimestampServer.Scheme -notin 'http','https') { throw 'Neplatna URL casovej peciatky.' }
$path = (Resolve-Path -LiteralPath $File).Path
if ((Get-FileHash -LiteralPath $path).Hash -ne $ExpectedSha256) { throw 'Odtlacok vstupneho EXE nesuhlasi.' }
$tool = (Get-Command signtool.exe -ErrorAction Stop).Source
$dest = Join-Path (Split-Path $path) 'HudbaDoTriedy-podpisane.exe'
if (Test-Path $dest) { throw 'Vystupne EXE uz existuje.' }
$staging = Join-Path (Split-Path $path) (([guid]::NewGuid().ToString('N')) + '.exe')
try {
    Copy-Item -LiteralPath $path -Destination $staging
    & $tool sign /fd SHA256 /s My /sha1 $SignerThumbprint /tr $TimestampServer.AbsoluteUri /td SHA256 $staging
    if ($LASTEXITCODE) { throw 'Podpis zlyhal.' }
    & $tool verify /pa /all /v $staging
    if ($LASTEXITCODE) { throw 'Podpis nie je doveryhodny.' }
    $signature = Get-AuthenticodeSignature -FilePath $staging
    if ($signature.Status -ne 'Valid' -or $signature.SignerCertificate.Thumbprint -ne $SignerThumbprint -or !$signature.TimeStamperCertificate) { throw 'Podpis alebo casova peciatka nesuhlasi.' }
    Move-Item -LiteralPath $staging -Destination $dest
    Get-FileHash -LiteralPath $dest
} finally {
    if (Test-Path $staging) { Remove-Item -LiteralPath $staging }
}
