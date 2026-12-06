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

    $seed = 'seed-b77e72ecffeee5a1'
    if (!(Test-Path (Join-Path $base "app-$seed"))) {
        [IO.File]::WriteAllBytes($archive, [Convert]::FromBase64String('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'))
        $extract = Join-Path $work 'seed'
        Expand-Archive $archive $extract
        $null = Install-Source $seed $extract
    }
    $seedStamp = Join-Path $base 'seed-version.txt'
    $seen = if (Test-Path $seedStamp) { [int](Get-Content $seedStamp -Raw) } else { 0 }
    $order = if ($previous -and $seen -gt 0 -and 5 -gt $seen) { @($candidate,$seed,$previous) } else { @($candidate,$previous,$seed) }
    $versions = $order | Where-Object { $_ -match '^([a-f0-9]{40}|seed-[a-f0-9]{16})$' } | Select-Object -Unique
    $started = $false
    foreach ($id in $versions) {
        try {
            Start-Version $id
            if ($id -eq $seed -or $id -eq $candidate) { [IO.File]::WriteAllText($seedStamp, [string][Math]::Max([int]$seen, 5)) }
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
