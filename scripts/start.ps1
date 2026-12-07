$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$base = Join-Path $env:LOCALAPPDATA 'B3D\YT-Karaoke'
$mutex = New-Object Threading.Mutex($false, 'Local\B3D_Karaoke_Start')
try { $locked = $mutex.WaitOne(120000) } catch [Threading.AbandonedMutexException] { $locked = $true }
if (!$locked) { throw 'Druhy spustac este pripravuje aplikaciu.' }
try {
    New-Item -ItemType Directory -Force $base | Out-Null
    $work = Join-Path $base ([Guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory $work | Out-Null
    Write-Host 'Kontrolujem subory vydania...'
    $uv = Join-Path $base 'uv-0.13.13.exe'
    $uvHash = '4a12fcdd93f9502ee58f5919c4492c70ceeff9380990f5a8eb296837afa2defd'
    if (!(Test-Path $uv)) {
        $zip = Join-Path $work 'uv.zip'
        Invoke-WebRequest -UseBasicParsing -Uri 'https://github.com/astral-sh/uv/releases/download/0.13.13/uv-x86_64-pc-windows-msvc.zip' -OutFile $zip
        if ((Get-FileHash $zip).Hash -ne 'b656d0fee47bfac6d2656743c74131b248aaadcfa7359fa0b0c05b07d8ed576a') { throw 'Kontrola archivu uv zlyhala.' }
        Expand-Archive $zip (Join-Path $work 'uv')
        Move-Item (Join-Path $work 'uv\uv.exe') $uv
    }
    if ((Get-FileHash $uv).Hash -ne $uvHash) { throw 'Kontrola nastroja uv zlyhala.' }

    $dir = Join-Path $base 'approved-SEED_HASH'
    if (!(Test-Path $dir)) {
        $archive = Join-Path $work 'app.zip'
        [IO.File]::WriteAllBytes($archive,[Convert]::FromBase64String('SEED_DATA'))
        $extract = Join-Path $work 'app'
        Expand-Archive $archive $extract
        Move-Item $extract $dir
    }
    $expected = SEED_FILES
    $files = @(Get-ChildItem -LiteralPath $dir -Force)
    if ($files.Count -ne $expected.Count) { throw 'Obsah priecinka aplikacie bol zmeneny.' }
    foreach ($file in $files) {
        if ($file.PSIsContainer -or !$expected.ContainsKey($file.Name) -or
            (Get-FileHash -LiteralPath $file.FullName).Hash -ne $expected[$file.Name]) {
            throw 'Kontrola integrity vydania zlyhala.'
        }
    }

    $requirements = Join-Path $dir 'requirements-windows.lock'
    $id = (Get-FileHash $requirements).Hash.Substring(0,20)
    $venv = Join-Path $base "runtime-school-31216-$id"
    $python = Join-Path $venv 'Scripts\python.exe'
    $pythonw = Join-Path $venv 'Scripts\pythonw.exe'
    $ready = Join-Path $venv 'prepared'
    if (!(Test-Path $ready) -or !(Test-Path $pythonw)) {
        Write-Host 'Prvy start: stahujem overene sucasti.'
        $env:UV_PYTHON_INSTALL_DIR = Join-Path $base 'python-school'
        & $uv --no-config venv --allow-existing --python 3.12.16 --managed-python $venv
        if ($LASTEXITCODE) { throw 'Priprava Pythonu zlyhala.' }
        & $uv --no-config pip sync --require-hashes --only-binary :all: --python $python --default-index https://pypi.org/simple $requirements
        if ($LASTEXITCODE) { throw 'Overenie alebo instalacia zamknutych balikov zlyhala.' }
        New-Item -ItemType File -Force $ready | Out-Null
    }
    $appFile = Join-Path $dir 'app.py'
    & $python -E -s -B $appFile --self-check
    if ($LASTEXITCODE) { throw 'Kontrola programu pri starte zlyhala.' }
    if ($env:B3D_KARAOKE_CHECK_ONLY -ne '1') {
        Start-Process -FilePath $pythonw -ArgumentList ('-E -s -B "' + $appFile + '"') -WorkingDirectory $dir
    }
} finally {
    if ($work -and (Test-Path $work)) { Remove-Item -Recurse -Force $work }
    $mutex.ReleaseMutex()
    $mutex.Dispose()
}
