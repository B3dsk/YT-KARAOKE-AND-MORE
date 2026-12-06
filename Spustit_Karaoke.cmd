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

    $seed = 'seed-9bad01edc121a0d4'
    if (!(Test-Path (Join-Path $base "app-$seed"))) {
        [IO.File]::WriteAllBytes($archive, [Convert]::FromBase64String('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'))
        $extract = Join-Path $work 'seed'
        Expand-Archive $archive $extract
        $null = Install-Source $seed $extract
    }
    $seedStamp = Join-Path $base 'seed-version.txt'
    $seen = if (Test-Path $seedStamp) { [int](Get-Content $seedStamp -Raw) } else { 0 }
    $order = if ($previous -and $seen -gt 0 -and 4 -gt $seen) { @($candidate,$seed,$previous) } else { @($candidate,$previous,$seed) }
    $versions = $order | Where-Object { $_ -match '^([a-f0-9]{40}|seed-[a-f0-9]{16})$' } | Select-Object -Unique
    $started = $false
    foreach ($id in $versions) {
        try {
            Start-Version $id
            if ($id -eq $seed -or $id -eq $candidate) { [IO.File]::WriteAllText($seedStamp, [string][Math]::Max([int]$seen, 4)) }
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
