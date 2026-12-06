$ErrorActionPreference = 'Stop'
Push-Location (Split-Path $PSScriptRoot -Parent)
try {
    New-Item -ItemType Directory -Force build | Out-Null
    python scripts/make_launcher.py --powershell-output build/start.ps1
    if ($LASTEXITCODE) { throw 'Priprava zdrojov zlyhala.' }
    $compiler = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
    & $compiler /nologo /target:winexe /platform:x64 /optimize+ /codepage:65001 /reference:System.Windows.Forms.dll /reference:System.Drawing.dll /win32icon:launcher/HudbaDoTriedy.ico /resource:build/start.ps1,start.ps1 /out:build/HudbaDoTriedy.exe launcher/Program.cs
    if ($LASTEXITCODE) { throw 'Zostavenie EXE zlyhalo.' }
} finally { Pop-Location }
