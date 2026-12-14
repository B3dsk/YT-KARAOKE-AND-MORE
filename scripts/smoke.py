"""Exercise the desktop UI, FFmpeg and real model with generated audio."""
import os
from pathlib import Path
import tempfile
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtWidgets import QApplication
from app import Window
from audio_engine import ffmpeg, export, youtube_url

assert youtube_url("https://youtu.be/VhqrVXJ2egw?list=radio").endswith("watch?v=VhqrVXJ2egw")
app = QApplication([])
ui = Window()
ui.show()
assert not ui.time_hint.isVisible()
ui.karaoke.setChecked(True)
assert ui.time_hint.isVisible()
ui.song.setChecked(True)
assert not ui.time_hint.isVisible()
assert ui.web.isChecked() and ui.url.isVisible()
with tempfile.TemporaryDirectory() as tmp:
    folder = Path(tmp)
    source = folder / "test.wav"
    ffmpeg("-f", "lavfi", "-i", "sine=frequency=250:duration=2", source)
    ui.local.setChecked(True)
    assert ui.karaoke.isChecked() and ui.time_hint.isVisible()
    assert ui.song.isEnabled() and ui.song.isVisible()
    assert ui.start.text() == "Vytvoriť karaoke MP3"
    ui.web.setChecked(True)
    assert ui.song.isEnabled() and ui.song.isVisible() and ui.song.isChecked()
    ui.local.setChecked(True)
    ui.file.setText(str(source))
    ui.percent = 80
    ui.folder.setText(str(folder))
    ui.start.click()
    deadline = time.monotonic() + 180
    while ui.worker and time.monotonic() < deadline:
        app.processEvents()
        time.sleep(0.01)
    assert ui.result and ui.result.exists() and ui.listen.isVisible()
    assert "karaoke" in ui.result.stem and "80 %" in ui.result.stem
    second = export(source, False, False, folder, folder, lambda *_: None)
    assert second != ui.result and second.exists()
    duplicate = export(source, False, False, folder, folder, lambda *_: None)
    assert duplicate != second and duplicate.exists()
    for result in (ui.result, second):
        ffmpeg("-i", result, "-f", "null", "-")
        assert result.stat().st_size > 60000
print("OK: GUI, MP3, kolízia názvov, karaoke a dekódovanie.")
