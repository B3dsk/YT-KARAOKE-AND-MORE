@echo off
setlocal
set "B3D_LAUNCHER=%~f0"
powershell.exe -NoProfile -Command "try { $s=[IO.File]::ReadAllText($env:B3D_LAUNCHER); & ([ScriptBlock]::Create(($s -split '(?m)^# B3D-START\r?\n',2)[1])) } catch { Write-Host $_.Exception.Message; exit 1 }"
if errorlevel 1 (
  pause
  exit /b 1
)
exit /b 0
# B3D-START
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$base = Join-Path $env:LOCALAPPDATA 'B3D\YT-Karaoke'
$repo = 'B3dsk/YT-KARAOKE-AND-MORE'
$mutex = New-Object Threading.Mutex($false, 'Local\B3D_Karaoke_Start')
try { $locked = $mutex.WaitOne(120000) } catch [Threading.AbandonedMutexException] { $locked = $true }
if (!$locked) { throw 'Druhy spustac este pripravuje aplikaciu. Skus to o chvilu.' }
try {
    New-Item -ItemType Directory -Force $base | Out-Null
    $work = Join-Path $base ([Guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory $work | Out-Null
    $archive = Join-Path $work 'program.zip'
    $pointer = Join-Path $base 'active.txt'
    $previous = if (Test-Path $pointer) { (Get-Content $pointer -Raw).Trim() }
    $uv = Join-Path $base 'uv-0.13.13.exe'
    if (!(Test-Path $uv)) {
        Write-Host 'Pripravujem nastroje pre Windows x64...'
        $zip = Join-Path $work 'uv.zip'
        Invoke-WebRequest -UseBasicParsing -Uri 'https://github.com/astral-sh/uv/releases/download/0.13.13/uv-x86_64-pc-windows-msvc.zip' -OutFile $zip
        if ((Get-FileHash $zip).Hash -ne 'b656d0fee47bfac6d2656743c74131b248aaadcfa7359fa0b0c05b07d8ed576a') { throw 'Kontrola balika uv zlyhala.' }
        Expand-Archive $zip (Join-Path $work 'uv')
        $exe = Get-ChildItem (Join-Path $work 'uv') -Recurse -Filter uv.exe | Select-Object -First 1
        Move-Item $exe.FullName $uv
    }

    function Install-Source($id, $sourceDir) {
        $dst = Join-Path $base "app-$id"
        if (!(Test-Path $dst)) {
            foreach ($name in @('app.py','audio_engine.py','requirements.txt')) {
                if (!(Test-Path (Join-Path $sourceDir $name) -PathType Leaf)) { throw "V baliku chyba $name" }
            }
            Move-Item $sourceDir $dst
        }
        return $dst
    }

    function Start-Version($id) {
        $dir = Join-Path $base "app-$id"
        $requirements = Join-Path $dir 'requirements.txt'
        $hash = (Get-FileHash $requirements).Hash.Substring(0,20)
        $venv = Join-Path $base "runtime-$hash"
        $python = Join-Path $venv 'Scripts\python.exe'
        $pythonw = Join-Path $venv 'Scripts\pythonw.exe'
        $ready = Join-Path $venv 'prepared'
        if (!(Test-Path $ready) -or !(Test-Path $pythonw)) {
            Write-Host 'Prvy start: stahujem prostredie a zvukove nastroje. Moze to trvat niekolko minut.'
            & $uv venv --allow-existing --python 3.12 --managed-python $venv
            if ($LASTEXITCODE) { throw 'Nepodarilo sa pripravit Python.' }
            & $uv pip sync --python $python --only-binary :all: --default-index https://pypi.org/simple $requirements
            if ($LASTEXITCODE) { throw 'Stahovanie zvukovych nastrojov zlyhalo.' }
            New-Item -ItemType File -Force $ready | Out-Null
        }
        $appFile = Join-Path $dir 'app.py'
        & $python $appFile --self-check
        if ($LASTEXITCODE) { throw 'Kontrola programu pri starte zlyhala.' }
        if ($env:B3D_KARAOKE_CHECK_ONLY -eq '1') { return }
        Start-Process -FilePath $pythonw -ArgumentList ('"' + $appFile + '"') -WorkingDirectory $dir
        $newPointer = Join-Path $work 'active.txt'
        [IO.File]::WriteAllText($newPointer, $id)
        if ([IO.File]::Exists($pointer)) {
            [IO.File]::Replace($newPointer, $pointer, (Join-Path $work 'old.txt'))
        } else {
            [IO.File]::Move($newPointer, $pointer)
        }
    }

    $candidate = $null
    Write-Host 'Kontrolujem verziu na GitHube...'
    try {
        $headers = @{ 'User-Agent' = 'B3D-Karaoke-Launcher' }
        $token = $env:GH_TOKEN
        if (!$token -and (Get-Command gh -ErrorAction SilentlyContinue)) {
            $token = & gh auth token --hostname github.com 2>$null
        }
        if ($token) { $headers.Authorization = "Bearer $token" }
        $rev = (Invoke-RestMethod "https://api.github.com/repos/$repo/commits/main" -Headers $headers -TimeoutSec 12).sha
        if ($rev -notmatch '^[a-f0-9]{40}$') { throw 'Neplatna revizia.' }
        if (!(Test-Path (Join-Path $base "app-$rev"))) {
            Invoke-WebRequest -UseBasicParsing "https://api.github.com/repos/$repo/zipball/$rev" -Headers $headers -OutFile $archive -TimeoutSec 60
            $extract = Join-Path $work 'github'
            Expand-Archive $archive $extract
            $dir = Get-ChildItem $extract -Directory | Select-Object -First 1
            $null = Install-Source $rev $dir.FullName
        }
        $candidate = $rev
    } catch {
        # Git Credential Manager can already have repository access on the owner's PC.
        if (Get-Command git -ErrorAction SilentlyContinue) {
            try {
                $env:GIT_TERMINAL_PROMPT = '0'
                $env:GCM_INTERACTIVE = 'Never'
                $mirror = Join-Path $base 'repo.git'
                if (!(Test-Path $mirror)) { & git init --bare --quiet $mirror }
                & git -C $mirror -c credential.interactive=false fetch --quiet --depth=1 "https://github.com/$repo.git" refs/heads/main 2>$null
                if ($LASTEXITCODE) { throw 'Repozitar nie je dostupny.' }
                $rev = & git -C $mirror rev-parse FETCH_HEAD
                if ($rev -notmatch '^[a-f0-9]{40}$') { throw 'Neplatna revizia.' }
                if (!(Test-Path (Join-Path $base "app-$rev"))) {
                    & git -C $mirror archive "--output=$archive" $rev app.py audio_engine.py requirements.txt
                    if ($LASTEXITCODE) { throw 'Citanie programu zlyhalo.' }
                    $extract = Join-Path $work 'git'
                    Expand-Archive $archive $extract
                    $null = Install-Source $rev $extract
                }
                $candidate = $rev
            } catch { $candidate = $null }
        }
        if (!$candidate) { Write-Host 'Aktualizacia nie je dostupna. Pouzijem lokalnu verziu.' }
    }

    $seed = 'seed-993800c53a2f876d'
    if (!(Test-Path (Join-Path $base "app-$seed"))) {
        [IO.File]::WriteAllBytes($archive, [Convert]::FromBase64String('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'))
        $extract = Join-Path $work 'seed'
        Expand-Archive $archive $extract
        $null = Install-Source $seed $extract
    }
    $seedStamp = Join-Path $base 'seed-version.txt'
    $seen = if (Test-Path $seedStamp) { [int](Get-Content $seedStamp -Raw) } else { 0 }
    $order = if ($previous -and $seen -gt 0 -and 2 -gt $seen) { @($candidate,$seed,$previous) } else { @($candidate,$previous,$seed) }
    $versions = $order | Where-Object { $_ -match '^([a-f0-9]{40}|seed-[a-f0-9]{16})$' } | Select-Object -Unique
    $started = $false
    foreach ($id in $versions) {
        try {
            Start-Version $id
            if ($id -eq $seed -or $id -eq $candidate) { [IO.File]::WriteAllText($seedStamp, [string][Math]::Max([int]$seen, 2)) }
            $started = $true
            break
        } catch { Write-Host $_.Exception.Message }
    }
    if (!$started) { throw 'Spustenie zlyhalo. Skontroluj internetove pripojenie a spravy vyssie.' }
} finally {
    if ($work -and (Test-Path $work)) { Remove-Item -Recurse -Force $work }
    $mutex.ReleaseMutex()
    $mutex.Dispose()
}
