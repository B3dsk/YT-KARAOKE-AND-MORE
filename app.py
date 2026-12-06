import sys
from pathlib import Path

from PySide6.QtCore import Qt, QSettings, QStandardPaths, QThread, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QApplication, QButtonGroup, QFileDialog, QFrame, QHBoxLayout,
    QLabel, QLineEdit, QMainWindow, QMessageBox, QProgressBar, QPushButton, QRadioButton,
    QStackedWidget, QVBoxLayout, QWidget)

from audio_engine import export, youtube_url

TITLE = "Hudba do triedy"
AUTHOR = "Created by Miloš Krupa · B3D"
AUDIENCE = "Pre učiteľky a učiteľov aj pre každého, kto s počítačom len začína."

STYLE = """
QWidget { background: #f5f4ed; color: #172f32; font: 11pt 'Segoe UI'; }
QFrame#card, QFrame#card QWidget { background: white; }
QFrame#card { border: 1px solid #d5dad3; border-radius: 12px; }
QLabel#brand { color: #007a70; font-weight: bold; }
QLabel#heading { font-size: 23pt; font-weight: 650; }
QLabel#label { font-weight: 600; }
QLabel#small { color: #56696a; font-size: 10pt; }
QLineEdit { padding: 9px; border: 1px solid #839996; border-radius: 5px; }
QLineEdit:focus { border: 2px solid #007066; }
QPushButton, QFrame#card QPushButton { background: #edf2ef; border: 1px solid #becbc6; border-radius: 5px; padding: 9px 14px; }
QPushButton:hover, QFrame#card QPushButton:hover { background: #dceae4; }
QPushButton#primary { background: #006a60; color: white; font-weight: bold; padding: 12px; border: 0; }
QPushButton#primary:hover { background: #00564f; }
QPushButton:disabled, QPushButton#primary:disabled { background: #d7ddda; color: #526461; }
QProgressBar { border: 0; background: #dce4df; border-radius: 3px; max-height: 7px; }
QProgressBar::chunk { background: #008477; border-radius: 3px; }
"""


class Worker(QThread):
    status = Signal(str, int)
    success = Signal(str)
    failure = Signal(str)

    def __init__(self, args):
        super().__init__()
        self.args = args

    def run(self):
        try:
            path = export(*self.args, self.status.emit)
        except Exception as exc:
            self.failure.emit(str(exc))
        else:
            self.success.emit(str(path))


def label(text, style="label"):
    item = QLabel(text)
    item.setObjectName(style)
    item.setWordWrap(True)
    return item


class Window(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(TITLE)
        self.setMinimumWidth(505)
        self.resize(650, 540)
        self.worker = None
        self.result = None
        self.settings = QSettings("B3D", "YT Karaoke and More")
        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(28, 22, 28, 22)
        layout.setSpacing(12)
        header = QHBoxLayout()
        header.addWidget(label(TITLE, "heading"), 1)
        credit = label(AUTHOR, "brand")
        credit.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        header.addWidget(credit)
        layout.addLayout(header)
        layout.addWidget(label(AUDIENCE, "small"))
        self.card = QFrame()
        self.card.setObjectName("card")
        layout.addWidget(self.card)
        form = QVBoxLayout(self.card)
        form.setContentsMargins(18, 16, 18, 16)
        form.setSpacing(10)
        sources = QHBoxLayout()
        self.web = QRadioButton("Odkaz z YouTube")
        self.local = QRadioButton("Súbor z počítača")
        self.source_group = QButtonGroup(self)
        for option in (self.web, self.local):
            self.source_group.addButton(option)
            sources.addWidget(option)
        self.web.setChecked(True)
        form.addLayout(sources)
        self.pages = QStackedWidget()
        self.url = QLineEdit()
        self.url.setAccessibleName("Odkaz na video z YouTube")
        self.url.setPlaceholderText("Sem vlož odkaz na YouTube")
        self.pages.addWidget(self.url)
        file_page = QWidget()
        file_row = QHBoxLayout(file_page)
        file_row.setContentsMargins(0, 0, 0, 0)
        self.file = QLineEdit()
        self.file.setPlaceholderText("Zvuk alebo video")
        self.file.setReadOnly(True)
        file_row.addWidget(self.file)
        browse = QPushButton("Vybrať súbor…")
        browse.clicked.connect(self.pick_file)
        file_row.addWidget(browse)
        self.pages.addWidget(file_page)
        form.addWidget(self.pages)
        self.notice = label("Použi skladbu, ktorú smieš stiahnuť a upraviť podľa podmienok YouTube a práv k nahrávke.", "small")
        form.addWidget(self.notice)
        self.local.toggled.connect(self.source_changed)
        form.addWidget(label("Čo chceš uložiť?"))
        formats = QHBoxLayout()
        self.song = QRadioButton("Celú skladbu ako MP3")
        self.karaoke = QRadioButton("Karaoke bez spevu")
        self.format_group = QButtonGroup(self)
        for option in (self.song, self.karaoke):
            self.format_group.addButton(option)
            formats.addWidget(option)
        self.song.setChecked(True)
        form.addLayout(formats)
        form.addWidget(label("Uložiť do priečinka"))
        destination = QHBoxLayout()
        default = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DownloadLocation)
        self.folder = QLineEdit(self.settings.value("destination", default))
        self.folder.setReadOnly(True)
        destination.addWidget(self.folder)
        change = QPushButton("Zmeniť…")
        change.clicked.connect(self.pick_dir)
        destination.addWidget(change)
        form.addLayout(destination)
        self.start = QPushButton("Uložiť MP3")
        self.start.setObjectName("primary")
        self.start.clicked.connect(self.begin)
        self.karaoke.toggled.connect(lambda checked: self.start.setText("Vytvoriť karaoke MP3" if checked else "Uložiť MP3"))
        layout.addWidget(self.start)
        self.status = label("", "small")
        self.bar = QProgressBar()
        self.bar.setTextVisible(False)
        layout.addWidget(self.status)
        layout.addWidget(self.bar)
        self.bar.hide()
        actions = QHBoxLayout()
        self.listen = QPushButton("Prehrať MP3")
        self.reveal = QPushButton("Otvoriť priečinok")
        for button in (self.listen, self.reveal):
            actions.addWidget(button)
            button.hide()
        self.listen.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.result))))
        self.reveal.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.result.parent))))
        layout.addLayout(actions)
        layout.addStretch()
        self.menuBar().addAction("O programe", self.about)
        self.url.setFocus()

    def about(self):
        QMessageBox.information(self, "O programe", f"{TITLE}\n{AUTHOR}\n\n{AUDIENCE}\n\nSťahovanie: yt-dlp a Deno. Zvuk: FFmpeg.\nKaraoke: UVR-MDX-NET-Inst_HQ_3 od Ultimate Vocal Remover a jeho vývojárov, MDX-Net od KUIELab. Výpočet: ONNX Runtime. Rozhranie: Qt for Python.\n\nModel sa pri prvom použití stiahne od autorov. Spracovanie zvuku prebieha v tomto počítači.")

    def source_changed(self, local):
        self.pages.setCurrentIndex(int(local))
        self.notice.setVisible(not local)

    def pick_file(self):
        value, _ = QFileDialog.getOpenFileName(self, "Vyber skladbu", "", "Hudba a video (*.mp3 *.m4a *.aac *.wav *.flac *.ogg *.opus *.mp4 *.mkv *.webm);;Všetky súbory (*)")
        if value:
            self.file.setText(value)

    def pick_dir(self):
        value = QFileDialog.getExistingDirectory(self, "Kam uložiť MP3?", self.folder.text())
        if value:
            self.folder.setText(value)
            self.settings.setValue("destination", value)

    def begin(self):
        if self.worker:
            return
        online = self.web.isChecked()
        source = self.url.text().strip() if online else self.file.text()
        try:
            if online:
                source = youtube_url(source)
            elif not Path(source).is_file():
                raise ValueError("Najskôr vyber skladbu z počítača.")
            folder = Path(self.folder.text())
            folder.mkdir(parents=True, exist_ok=True)
        except (ValueError, OSError) as exc:
            QMessageBox.information(self, "Pripraviť skladbu", str(exc))
            return
        cache = Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppLocalDataLocation)) / "models"
        self.worker = Worker((source, online, self.karaoke.isChecked(), folder, cache))
        self.worker.status.connect(self.update_status)
        self.worker.success.connect(self.completed)
        self.worker.failure.connect(self.failed)
        self.worker.finished.connect(self.finished)
        self.card.setEnabled(False)
        self.start.setEnabled(False)
        self.listen.hide()
        self.reveal.hide()
        self.update_status("Pripravujem skladbu…", -1)
        self.bar.show()
        self.worker.start()

    def update_status(self, message, value):
        self.status.setText(message if value < 0 else f"{message} {value} %")
        self.bar.setRange(0, 0 if value < 0 else 100)
        self.bar.setValue(max(0, value))

    def completed(self, value):
        self.result = Path(value)
        self.status.setText("Uložené: " + value)
        self.listen.show()
        self.reveal.show()

    def failed(self, message):
        self.status.setText("Skladbu sa nepodarilo uložiť.")
        QMessageBox.warning(self, "Spracovanie sa nepodarilo", message)

    def finished(self):
        self.worker.deleteLater()
        self.worker = None
        self.bar.hide()
        self.card.setEnabled(True)
        self.start.setEnabled(True)

    def closeEvent(self, event):
        if self.worker and self.worker.isRunning():
            QMessageBox.information(self, "Prebieha spracovanie", "Počkaj na dokončenie skladby.")
            event.ignore()
        else:
            super().closeEvent(event)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setApplicationName("YT Karaoke and More")
    app.setApplicationDisplayName(TITLE)
    app.setOrganizationName("B3D")
    app.setStyle("Fusion")
    app.setStyleSheet(STYLE)
    window = Window()
    if "--self-check" in sys.argv:
        from audio_engine import ffmpeg
        ffmpeg("-version")
        sys.exit(0)
    window.show()
    sys.exit(app.exec())
