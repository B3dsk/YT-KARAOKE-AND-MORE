"""Collect notices from the exact Windows environment exercised by CI."""
import importlib.metadata as md
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

import imageio_ffmpeg

root = Path(__file__).resolve().parents[1]
out = root / "license-evidence"
out.mkdir(exist_ok=True)
inventory = json.loads((root / "licenses/windows-packages.json").read_text(encoding="utf-8"))
def normalize(name):
    return re.sub(r"[-_.]+", "-", name).lower()
wanted = {normalize(row["name"]): row["version"] for row in inventory}
installed = {normalize(d.metadata["Name"]): d.version for d in md.distributions()}
if wanted != installed:
    raise RuntimeError(f"Rozdiel medzi schválenou a nainštalovanou sadou: {wanted.items() ^ installed.items()}")
tokens = ("license", "licence", "copying", "notice", "copyright", "attribution", "third_party", "third-party")
included = {}
for d in md.distributions():
    name = d.metadata["Name"]
    included[name] = []
    for item in d.files or ():
        if not any(t in str(item).lower() for t in tokens):
            continue
        path = Path(d.locate_file(item))
        if path.is_file():
            dest = out / "packages" / name / str(item).replace("..", "__")
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, dest)
            included[name].append(str(item))
(out / "collected-files.json").write_text(json.dumps(included, indent=2), encoding="utf-8")
python = out / "CPython"
python.mkdir(exist_ok=True)
base = Path(sys.base_prefix)
for path in base.rglob("*"):
    if path.is_file() and any(t in str(path.relative_to(base)).lower() for t in tokens):
        dest = python / path.relative_to(base)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, dest)
if not any(p.is_file() for p in python.rglob("*")):
    raise RuntimeError("Chýbajú licenčné podklady Pythonu.")
exe = Path(imageio_ffmpeg.get_ffmpeg_exe())
for option in ("-version", "-buildconf", "-L"):
    result = subprocess.run([str(exe), option], capture_output=True, check=True, timeout=30)
    text = (result.stdout + result.stderr).decode("utf-8", errors="replace")
    if option == "-buildconf" and "--enable-nonfree" in text:
        raise RuntimeError("FFmpeg nonfree build")
    (out / ("ffmpeg" + option + ".txt")).write_text(text, encoding="utf-8")
(out / "runtime.txt").write_text(f"Python {sys.version}\n{exe.name} SHA-256 {hashlib.sha256(exe.read_bytes()).hexdigest()}\n", encoding="utf-8")
shutil.copytree(root / "licenses", out / "upstream", dirs_exist_ok=True)
