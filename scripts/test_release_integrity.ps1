$ErrorActionPreference = 'Stop'
$base = Join-Path $env:LOCALAPPDATA 'B3D\YT-Karaoke'
$app = Get-ChildItem "$base/approved-*/app.py" | Select-Object -First 1
if (!$app) { throw 'Chyba schvaleny seed.' }
$original = [IO.File]::ReadAllBytes($app.FullName)
try {
    [IO.File]::AppendAllText($app.FullName, '# integrity test')
    $p = Start-Process ./build/HudbaDoTriedy.exe -PassThru -Wait
    if ($p.ExitCode -eq 0) { throw 'Zmeneny kod bol prijaty.' }
    if (!(Select-String -Quiet -SimpleMatch 'Kontrola integrity vydania zlyhala' -Path "$base/launcher-$($p.Id).log")) { throw 'Neocakavany dovod zlyhania.' }
} finally { [IO.File]::WriteAllBytes($app.FullName, $original) }

$uv = Join-Path $base 'uv-0.13.13.exe'
$python = (Get-ChildItem "$base/runtime-school-*/Scripts/python.exe").FullName
$destination = Join-Path $env:RUNNER_TEMP 'wrong-hash-test'
$bad = Join-Path $env:RUNNER_TEMP 'bad-wheel.txt'
Set-Content -Encoding ascii -Path $bad -Value ('certifi==2026.11.20 --hash=sha256:' + ('0' * 64))
$log = & $uv --no-cache pip install --target $destination --python $python --no-deps --only-binary :all: --require-hashes -r $bad 2>&1
if ($LASTEXITCODE -eq 0 -or ($log -join ' ') -notmatch 'hash mismatch|does not match|do not match') { throw "Negativny test hashu zlyhal: $log" }
$global:LASTEXITCODE = 0
