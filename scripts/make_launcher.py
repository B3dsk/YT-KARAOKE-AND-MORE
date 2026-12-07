"""Generate a standalone Windows launcher with an offline source fallback."""
import argparse
import base64
import hashlib
import io
from pathlib import Path
import zipfile


root = Path(__file__).resolve().parents[1]
buffer = io.BytesIO()
sources = ("app.py", "audio_engine.py", "requirements-windows.lock", "THIRD_PARTY_NOTICES.md", "licenses/UVR-MIT.txt")
hashes = {}
with zipfile.ZipFile(buffer, "w") as archive:
    for name in sources:
        entry = zipfile.ZipInfo(Path(name).name)
        entry.compress_type = zipfile.ZIP_DEFLATED
        content = (root / name).read_bytes()
        hashes[entry.filename] = hashlib.sha256(content).hexdigest()
        archive.writestr(entry, content)
data = buffer.getvalue()
ps = (root / "scripts/start.ps1").read_text().replace("SEED_HASH", hashlib.sha256(data).hexdigest()[:16])
ps = ps.replace("SEED_FILES", "@{" + ";".join(f"'{name}'='{digest}'" for name, digest in hashes.items()) + "}")
ps = ps.replace("SEED_DATA", base64.b64encode(data).decode())
header = r"""@echo off
setlocal
set "B3D_LAUNCHER=%~f0"
powershell.exe -NoProfile -Command "try { $s=[IO.File]::ReadAllText($env:B3D_LAUNCHER); & ([ScriptBlock]::Create(($s -split '(?m)^# B3D-START\r?\n',2)[1])) } catch { Write-Host $_.Exception.Message; exit 1 }"
if errorlevel 1 (
  pause
  exit /b 1
)
exit /b 0
# B3D-START
"""
(root / "Spustit_Karaoke.cmd").write_bytes((header + ps).replace("\n", "\r\n").encode("ascii"))

parser = argparse.ArgumentParser()
parser.add_argument("--powershell-output", type=Path)
output = parser.parse_args().powershell_output
if output:
    output.write_bytes(ps.encode("ascii"))
