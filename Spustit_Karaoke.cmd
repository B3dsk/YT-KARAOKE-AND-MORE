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

    $seed = 'seed-2ece88b0a89223f4'
    if (!(Test-Path (Join-Path $base "app-$seed"))) {
        [IO.File]::WriteAllBytes($archive, [Convert]::FromBase64String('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'))
        $extract = Join-Path $work 'seed'
        Expand-Archive $archive $extract
        $null = Install-Source $seed $extract
    }
    $seedStamp = Join-Path $base 'seed-version.txt'
    $seen = if (Test-Path $seedStamp) { [int](Get-Content $seedStamp -Raw) } else { 0 }
    $order = if ($previous -and $seen -gt 0 -and 1 -gt $seen) { @($candidate,$seed,$previous) } else { @($candidate,$previous,$seed) }
    $versions = $order | Where-Object { $_ -match '^([a-f0-9]{40}|seed-[a-f0-9]{16})$' } | Select-Object -Unique
    $started = $false
    foreach ($id in $versions) {
        try {
            Start-Version $id
            if ($id -eq $seed -or $id -eq $candidate) { [IO.File]::WriteAllText($seedStamp, [string][Math]::Max([int]$seen, 1)) }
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
