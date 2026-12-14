from tempfile import TemporaryDirectory
import sys
from pathlib import Path

from PySide6.QtCore import QPointF, Qt, QSettings, QStandardPaths, QThread, QUrl, Signal
from PySide6.QtGui import QColor, QDesktopServices, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (QApplication, QButtonGroup, QFileDialog, QFrame, QHBoxLayout,
    QLabel, QLineEdit, QMainWindow, QMessageBox, QProgressBar, QPushButton, QRadioButton,
    QStackedWidget, QVBoxLayout, QWidget, QDialog, QComboBox, QPlainTextEdit)
from urllib.parse import urlencode, quote

from PySide6.QtWidgets import QSlider
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from audio_engine import fetch_track, export, youtube_url

TITLE = "Hudba do triedy"
AUTHOR = "Created by Miloš Krupa · B3D"
AUDIENCE = "Hudobný sprievod pre učiteľky a učiteľov základných škôl. Aj pre tých, ktorí s počítačom len začínajú."

ICON_SVG = b"""<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256" viewBox="0 0 256 256">
  <rect x="4" y="12" width="248" height="236" rx="45" fill="#d6aa73"/>
  <rect x="4" y="7" width="248" height="230" rx="45" fill="#173f39"/>
  <g transform="rotate(-6 128 128)">
    <path d="M22 104h212 M22 121h212 M22 138h212 M22 155h212 M22 172h212" fill="none" stroke="#719183" stroke-width="3" stroke-linecap="round"/>
    <path d="M62 167V110l42-12v57" fill="none" stroke="#f4ce91" stroke-width="7" stroke-linejoin="round"/>
    <path d="M59 106l48-14v11l-48 14z" fill="#f4ce91"/>
    <ellipse cx="52" cy="169" rx="14" ry="10" fill="#f4ce91"/>
    <ellipse cx="94" cy="157" rx="14" ry="10" fill="#f4ce91"/>
    <path d="M161 139V78" stroke="#dcead4" stroke-width="7"/>
    <ellipse cx="151" cy="141" rx="14" ry="10" fill="#dcead4"/>
    <path d="M212 154V97" stroke="#eca58c" stroke-width="7"/>
    <ellipse cx="202" cy="156" rx="14" ry="10" fill="#eca58c"/>
  </g>
</svg>
"""

STYLE = """
QWidget { background: #f7f3e8; color: #233c38; font: 10.5pt 'Segoe UI'; }
QFrame#board { background: #173f39; border-radius: 14px; border-bottom: 4px solid #d6aa73; }
QFrame#board QLabel, QFrame#board QWidget { background: transparent; }
QLabel#heading { color: #fff7db; font: bold 26pt Georgia; }
QLabel#brand { color: #f0d6a1; font-weight: 600; font-size: 9pt; }
QLabel#intro { color: #e2eee6; font-size: 10pt; }
QFrame#card { background: #fffdf8; border: 1px solid #d5d9c9; border-radius: 12px; }
QFrame#card QWidget { background: transparent; }
QLabel#label { font-weight: bold; color: #264b41; font-size: 12pt; }
QLabel#small { color: #4e625b; font-size: 9.5pt; }
QFrame#card QLineEdit { background: white; border: 1px solid #94aba0; border-radius: 6px; padding: 8px; }
QFrame#card QLineEdit:focus { border: 2px solid #277156; padding: 7px; }
QFrame#card QRadioButton { border: 1px solid #c8d3c7; border-radius: 7px; padding: 7px 8px; spacing: 7px; }
QFrame#card QRadioButton:checked { background: #e7f2e6; border-color: #568369; color: #143f31; }
QFrame#card QRadioButton:hover { border-color: #568369; }
QRadioButton::indicator { width: 14px; height: 14px; }
QRadioButton::indicator:unchecked { border: 1px solid #839789; border-radius: 7px; background: white; }
QRadioButton::indicator:checked { border: 1px solid #245e42; border-radius: 7px; background: qradialgradient(cx:0.5, cy:0.5, radius:0.5, fx:0.5, fy:0.5, stop:0.52 #387753, stop:0.56 white); }
QPushButton, QFrame#card QPushButton { background: #eff2e7; border: 1px solid #aebdae; border-radius: 6px; padding: 8px 12px; }
QPushButton:hover, QFrame#card QPushButton:hover { background: #e3ebdf; }
QPushButton#primary { background: #235d46; color: white; font-weight: bold; font-size: 12pt; padding: 11px; border: 0; }
QPushButton#primary:hover { background: #184a38; }
QPushButton:focus, QFrame#card QRadioButton:focus { border: 2px solid #bd722b; }
QPushButton:disabled, QPushButton#primary:disabled { background: #d7ddda; color: #526461; }
QSlider::groove:horizontal { height: 6px; border-radius: 3px; background: #dce4df; }
QSlider::sub-page:horizontal { background: #387753; border-radius: 3px; }
QSlider::handle:horizontal { width: 18px; margin: -6px 0; border-radius: 9px; background: #235d46; }
QSlider::handle:horizontal:hover { background: #bd722b; }
QProgressBar { border: 0; background: #dce4df; border-radius: 3px; max-height: 7px; }
QProgressBar::chunk { background: #387753; border-radius: 3px; }
"""


class Worker(QThread):
    status = Signal(str, int)
    success = Signal(str)
    failure = Signal(str)

    def __init__(self, args, percent, track):
        super().__init__()
        self.args = args
        self.percent = percent
        self.track = track

    def run(self):
        try:
            path = export(*self.args, self.status.emit, percent=self.percent, track=self.track)
        except Exception as exc:
            self.failure.emit(str(exc))
        else:
            self.success.emit(str(path))


def label(text, style="label"):
    item = QLabel(text)
    item.setObjectName(style)
    item.setWordWrap(True)
    return item


class MusicStaff(QWidget):
    """Small chalk illustration in the header."""
    def __init__(self):
        super().__init__()
        self.setFixedSize(126, 48)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.translate(4, 8)
        painter.rotate(-5)
        painter.setPen(QPen(QColor("#668d7e"), 1))
        for y in range(12, 33, 5):
            painter.drawLine(1, y, 117, y)
        for x, y, color in [(18, 30, "#edc888"), (38, 25, "#edc888"), (72, 20, "#dcead4"), (99, 27, "#eca58c")]:
            painter.setBrush(QColor(color))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(QPointF(x, y), 5, 3.5)
            painter.setPen(QPen(QColor(color), 2))
            painter.drawLine(x+4, y, x+4, y-18)
        painter.setPen(QPen(QColor("#edc888"), 3))
        painter.drawLine(22, 12, 42, 7)
        painter.end()


class Download(QThread):
    status = Signal(str, int)

    def __init__(self, url, directory):
        super().__init__()
        self.url = url
        self.directory = directory
        self.track = None
        self.error = ""

    def run(self):
        try:
            self.track = fetch_track(self.url, self.directory, self.status.emit)
        except Exception as exc:
            self.error = str(exc)


class TempoDialog(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle("Spomaliť alebo zrýchliť skladbu")
        self.setMinimumWidth(460)
        layout = QVBoxLayout(self)
        layout.setSpacing(14)
        self.title = label("")
        self.title.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.title)
        self.info = label("Načítavam zvuk…", "small")
        layout.addWidget(self.info)
        self.player = QMediaPlayer(self)
        self.audio = QAudioOutput(self)
        self.player.setAudioOutput(self.audio)
        if self.player.pitchCompensationAvailability() == QMediaPlayer.PitchCompensationAvailability.Available:
            self.player.setPitchCompensation(True)
        self.seek = QSlider(Qt.Orientation.Horizontal)
        self.seek.setAccessibleName("Poloha v skladbe")
        self.seek.setRange(0, 0)
        self.seek.actionTriggered.connect(lambda _: self.player.setPosition(self.seek.sliderPosition()))
        self.player.durationChanged.connect(lambda ms: self.seek.setMaximum(ms))
        self.player.positionChanged.connect(self.position)
        layout.addWidget(self.seek)
        row = QHBoxLayout()
        self.play = QPushButton("Prehrať")
        self.play.clicked.connect(self.toggle)
        self.player.playingChanged.connect(lambda on: self.play.setText("Pozastaviť" if on else "Prehrať"))
        self.clock = QLabel("0:00 / 0:00")
        row.addWidget(self.play)
        row.addStretch()
        row.addWidget(self.clock)
        layout.addLayout(row)
        self.value = label("Tempo 100 %")
        layout.addWidget(self.value)
        self.speed = QSlider(Qt.Orientation.Horizontal)
        self.speed.setAccessibleName("Tempo v percentách")
        self.speed.setRange(50, 150)
        self.speed.setValue(100)
        self.speed.setPageStep(5)
        self.speed.valueChanged.connect(self.change_speed)
        layout.addWidget(self.speed)
        row = QHBoxLayout()
        row.addWidget(QLabel("Pomalšie  50 %"))
        reset = QPushButton("Pôvodné tempo")
        reset.clicked.connect(lambda: self.speed.setValue(100))
        row.addWidget(reset)
        row.addWidget(QLabel("150 %  Rýchlejšie"))
        layout.addLayout(row)
        row = QHBoxLayout()
        for caption, action in (("Zrušiť", self.reject), ("Použiť tempo", self.accept)):
            button = QPushButton(caption)
            button.clicked.connect(action)
            if caption == "Použiť tempo":
                button.setObjectName("primary")
            row.addWidget(button)
        layout.addLayout(row)
        self.player.errorOccurred.connect(self.error)
        self.player.mediaStatusChanged.connect(self.loaded)

    def loaded(self, status):
        if status == QMediaPlayer.MediaStatus.LoadedMedia:
            self.info.setText("Počúvate pôvodnú nahrávku. Tempo sa použije aj pri ukladaní MP3.")
            self.play.setEnabled(True)

    def error(self, *_):
        self.info.setText("Zvuk sa nepodarilo prehrať. Skúste inú nahrávku.")
        self.play.setEnabled(False)

    def toggle(self):
        if self.player.isPlaying():
            self.player.pause()
        else:
            self.player.play()

    def position(self, ms):
        if not self.seek.isSliderDown():
            self.seek.setValue(ms)
        def stamp(t):
            return f"{t // 60000}:{t // 1000 % 60:02}"
        self.clock.setText(f"{stamp(ms)} / {stamp(self.player.duration())}")

    def change_speed(self, percent):
        self.value.setText(f"Tempo {percent} %")
        self.player.setPlaybackRate(percent / 100)

    def preview(self, path, title, percent):
        self.title.setText(title)
        self.play.setEnabled(False)
        self.player.setSource(QUrl.fromLocalFile(str(path.resolve())))
        self.speed.setValue(percent)
        self.player.play()
        accepted = self.exec()
        self.player.stop()
        self.player.setSource(QUrl())
        self.deleteLater()
        return self.speed.value() if accepted else percent


class Window(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(TITLE)
        self.setMinimumWidth(505)
        self.resize(680, 560)
        self.worker = None
        self.result = None
        self.settings = QSettings("B3D", "YT Karaoke and More")
        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(20, 12, 20, 15)
        layout.setSpacing(12)
        board = QFrame()
        board.setObjectName("board")
        header = QHBoxLayout(board)
        header.setContentsMargins(18, 12, 18, 15)
        copy = QVBoxLayout()
        copy.addWidget(label(TITLE, "heading"))
        copy.addWidget(label(AUDIENCE, "intro"))
        header.addLayout(copy, 1)
        signature = QVBoxLayout()
        credit = label(AUTHOR, "brand")
        credit.setWordWrap(False)
        signature.addWidget(credit, 0, Qt.AlignmentFlag.AlignRight)
        signature.addWidget(MusicStaff(), 0, Qt.AlignmentFlag.AlignRight)
        header.addLayout(signature)
        layout.addWidget(board)
        self.card = QFrame()
        self.card.setObjectName("card")
        layout.addWidget(self.card)
        form = QVBoxLayout(self.card)
        form.setContentsMargins(18, 16, 18, 16)
        form.setSpacing(10)
        form.addWidget(label("Vyberte zdroj skladby"))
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
        self.url.setPlaceholderText("Sem vložte odkaz na video z YouTube")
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
        self.notice = label("Vyberte skladbu, ktorú smiete stiahnuť a upraviť.", "small")
        form.addWidget(self.notice)
        self.tempo_button = QPushButton("Spomaliť / zrýchliť…")
        self.tempo_button.clicked.connect(self.preview)
        self.preview_dir = None
        self.reset_tempo()
        for signal in (self.url.textChanged, self.file.textChanged, self.local.toggled):
            signal.connect(self.reset_tempo)
        self.youtube_karaoke = False
        self.local.toggled.connect(self.source_changed)
        form.addWidget(label("Čo si chcete pripraviť?"))
        formats = QHBoxLayout()
        self.song = QRadioButton("Pôvodnú skladbu")
        self.karaoke = QRadioButton("Karaoke bez spevu")
        self.format_group = QButtonGroup(self)
        for option in (self.song, self.karaoke):
            self.format_group.addButton(option)
            formats.addWidget(option)
        self.song.setChecked(True)
        formats.addWidget(self.tempo_button)
        form.addLayout(formats)
        self.time_hint = label(
            "Spev oddeľuje váš počítač. Podľa dĺžky skladby a výkonu počítača "
            "to môže trvať niekoľko minút. Počas spracovania nechajte aplikáciu otvorenú.",
            "small",
        )
        self.time_hint.setVisible(self.karaoke.isChecked())
        self.karaoke.toggled.connect(self.time_hint.setVisible)
        form.addWidget(self.time_hint)
        form.addWidget(label("Kam sa uloží MP3?"))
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
        self.status.hide()
        actions = QHBoxLayout()
        self.listen = QPushButton("Prehrať MP3")
        self.reveal = QPushButton("Otvoriť priečinok")
        for button in (self.listen, self.reveal):
            actions.addWidget(button)
            button.hide()
        self.listen.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.result))))
        self.reveal.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.result.parent))))
        layout.addLayout(actions)

        self.menuBar().addAction("O programe", self.about)
        self.menuBar().addAction("Licencie", self.licenses)
        contact = QPushButton("Kontakt na vývojára")
        contact.setToolTip("Návrhy nových funkcií, hlásenie chýb a pripomienky")
        contact.clicked.connect(self.feedback)
        layout.addWidget(contact)
        self.menuBar().addAction("Kontakt na vývojára", self.feedback)
        self.url.setFocus()

    def feedback(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Kontakt a spätná väzba")
        dialog.resize(500, 380)
        form = QVBoxLayout(dialog)
        address = "krupa.milos258@gmail.com"
        form.addWidget(label("Miloš Krupa · B3D"))
        form.addWidget(label(address, "small"))
        copy_address = QPushButton("Kopírovať e-mail")
        copy_address.clicked.connect(lambda: QApplication.clipboard().setText(address))
        form.addWidget(copy_address)
        category = QComboBox()
        category.addItems(["Návrh novej funkcie", "Nahlásenie chyby", "Iná pripomienka"])
        form.addWidget(category)
        message = QPlainTextEdit()
        message.setAccessibleName("Vaša správa")
        message.setPlaceholderText("Napíšte svoj návrh alebo pripomienku…")
        form.addWidget(message)
        form.addWidget(label("Neposielajte osobné údaje žiakov. Správa sa neukladá ani automaticky neodosiela. Otvorí sa vo vašej e-mailovej aplikácii.", "small"))
        send = QPushButton("Otvoriť pripravený e-mail")
        form.addWidget(send)
        def prepare():
            body = message.toPlainText().strip()
            if not body or len(body) > 1500:
                QMessageBox.information(dialog, "Správa", "Napíšte správu s dĺžkou 1 až 1500 znakov.")
                return
            query = urlencode({"subject": TITLE + " – " + category.currentText(), "body": body}, quote_via=quote)
            if not QDesktopServices.openUrl(QUrl("mailto:" + address + "?" + query)):
                QMessageBox.warning(dialog, "E-mail", "Poštovú aplikáciu sa nepodarilo otvoriť. Skopírujte adresu a správu do svojho e-mailu.")
        send.clicked.connect(prepare)
        dialog.exec()

    def licenses(self):
        path = Path(__file__).with_name("THIRD_PARTY_NOTICES.md")
        dialog = QDialog(self)
        dialog.setWindowTitle("Licencie komponentov")
        dialog.resize(640, 450)
        view = QPlainTextEdit(dialog)
        view.setReadOnly(True)
        view.setPlainText(path.read_text(encoding="utf-8"))
        QVBoxLayout(dialog).addWidget(view)
        dialog.exec()

    def about(self):
        QMessageBox.information(self, "O programe", f"{TITLE}\n{AUTHOR}\n\n{AUDIENCE}\n\nSťahovanie: yt-dlp a Deno. Zvuk: FFmpeg.\nKaraoke: UVR-MDX-NET-Inst_HQ_3 od Ultimate Vocal Remover a jeho vývojárov, MDX-Net od KUIELab. Výpočet: ONNX Runtime. Rozhranie: Qt for Python.\n\nModel sa pri prvom použití stiahne od autorov. Spracovanie zvuku prebieha v tomto počítači.")

    def source_changed(self, local):
        self.pages.setCurrentIndex(int(local))
        self.notice.setVisible(not local)
        if local:
            self.youtube_karaoke = self.karaoke.isChecked()
            self.karaoke.setChecked(True)
        else:
            (self.karaoke if self.youtube_karaoke else self.song).setChecked(True)

    def reset_tempo(self, *_):
        self.percent = 100
        self.tempo_button.setText("Spomaliť / zrýchliť…")
        self.track = None
        if self.preview_dir:
            self.preview_dir.cleanup()
            self.preview_dir = None

    def preview(self):
        if self.web.isChecked():
            try:
                url = youtube_url(self.url.text().strip())
            except ValueError as exc:
                QMessageBox.information(self, TITLE, str(exc))
                return
            if not self.track:
                self.preview_dir = TemporaryDirectory(ignore_cleanup_errors=True)
                self.worker = Download(url, Path(self.preview_dir.name))
                self.worker.status.connect(self.update_status)
                self.worker.finished.connect(self.downloaded)
                self.card.setEnabled(False)
                self.start.setEnabled(False)
                self.listen.hide()
                self.reveal.hide()
                self.bar.show()
                self.worker.start()
                return
            path, title = self.track
        else:
            path = Path(self.file.text())
            if not path.is_file():
                QMessageBox.information(self, TITLE, "Najskôr vyberte súbor z počítača.")
                return
            title = path.stem
        self.percent = TempoDialog(self).preview(path, title, self.percent)
        self.tempo_button.setText(f"Tempo {self.percent} %  ·  Zmeniť…")

    def downloaded(self):
        self.track = self.worker.track
        error = self.worker.error
        self.finished()
        self.status.hide()
        if self.track:
            self.preview()
        else:
            self.reset_tempo()
            QMessageBox.warning(self, "Náhľad sa nepodarilo načítať", error)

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
        self.worker = Worker((source, online, self.karaoke.isChecked(), folder, cache), self.percent, self.track)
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
        self.status.show()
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
            self.reset_tempo()
            super().closeEvent(event)


if __name__ == "__main__":
    if sys.platform == "win32":
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("B3D.HudbaDoTriedy")
    app = QApplication(sys.argv)
    image = QPixmap()
    if not image.loadFromData(ICON_SVG, "SVG"):
        raise RuntimeError("Ikonu aplikácie sa nepodarilo načítať.")
    app.setWindowIcon(QIcon(image))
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
