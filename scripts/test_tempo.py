"""Offline check of live playback, cached download and pitch-preserving MP3 export."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from unittest.mock import patch

import imageio_ffmpeg
import numpy as np
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication
from app import Window, TempoDialog, STYLE
from audio_engine import export, ffmpeg


def decoded(path):
    raw = subprocess.check_output([imageio_ffmpeg.get_ffmpeg_exe(), "-loglevel", "error",
                                   "-i", str(path), "-ac", "1", "-ar", "16000", "-f", "f32le", "-"])
    return np.frombuffer(raw, dtype="<f4")


def wait_until(done):
    deadline = time.monotonic() + 12
    while not done():
        assert time.monotonic() < deadline
        app.processEvents()
        time.sleep(.01)


app = QApplication([])
app.setStyleSheet(STYLE)
ui = Window()
ui.show()
with tempfile.TemporaryDirectory() as tmp:
    folder = Path(tmp)
    source = folder / "test.wav"
    ffmpeg("-f", "lavfi", "-i", "sine=frequency=440:duration=6", source)
    for percent in (50, 80, 100, 125, 150):
        path = export(source, False, False, folder, folder, lambda *_: None, percent)
        data = decoded(path)
        assert abs(len(data) / 16000 - 600 / percent) < .1
        assert abs(np.abs(np.fft.rfft(data[16000:32000])).argmax() - 440) <= 2

    positions = []
    def adjust():
        dialog = ui.findChild(TempoDialog)
        if dialog is None:
            return
        positions.append((dialog.player.position(), dialog.player.isPlaying()))
        if len(positions) == 1:
            dialog.speed.setValue(75)
        else:
            positions.append(dialog.player.playbackRate())
            dialog.accept()
            timer.stop()

    timer = QTimer()
    timer.setInterval(800)
    timer.timeout.connect(adjust)
    ui.folder.setText(tmp)
    ui.url.setText("https://youtu.be/VhqrVXJ2egw")
    with patch("app.fetch_track", return_value=(source, "Preview")) as download:
        timer.start()
        ui.tempo_button.click()
        wait_until(lambda: ui.worker is None)
        print(positions)
        assert positions[0][1] and positions[1][1] and positions[1][0] > positions[0][0] > 0
        assert positions[2] == .75 and ui.percent == 75
        ui.start.click()
        wait_until(lambda: ui.worker is None)
        assert abs(len(decoded(ui.result)) / 16000 - 8) < .1
        download.assert_called_once()
    ui.url.clear()
    assert ui.track is None and ui.percent == 100
    ui.close()
print("OK")
