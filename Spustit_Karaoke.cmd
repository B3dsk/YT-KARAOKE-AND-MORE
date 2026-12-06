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

    $seed = 'seed-0f6cc88719e76e6e'
    if (!(Test-Path (Join-Path $base "app-$seed"))) {
        [IO.File]::WriteAllBytes($archive, [Convert]::FromBase64String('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'))
        $extract = Join-Path $work 'seed'
        Expand-Archive $archive $extract
        $null = Install-Source $seed $extract
    }
    $seedStamp = Join-Path $base 'seed-version.txt'
    $seen = if (Test-Path $seedStamp) { [int](Get-Content $seedStamp -Raw) } else { 0 }
    $order = if ($previous -and $seen -gt 0 -and 3 -gt $seen) { @($candidate,$seed,$previous) } else { @($candidate,$previous,$seed) }
    $versions = $order | Where-Object { $_ -match '^([a-f0-9]{40}|seed-[a-f0-9]{16})$' } | Select-Object -Unique
    $started = $false
    foreach ($id in $versions) {
        try {
            Start-Version $id
            if ($id -eq $seed -or $id -eq $candidate) { [IO.File]::WriteAllText($seedStamp, [string][Math]::Max([int]$seen, 3)) }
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
