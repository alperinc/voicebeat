"""Recordings page: what to record, the record button and the list of finished recordings."""
import os
import subprocess
from datetime import datetime
from pathlib import Path

import soundfile as sf
from PyQt6.QtCore import QFile, QSize, QStandardPaths, Qt, QUrl, pyqtSignal
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import (
    QButtonGroup, QFrame, QHBoxLayout, QLabel, QMessageBox, QPushButton, QScrollArea, QVBoxLayout, QWidget,
)

from .i18n import T
from .icons import icon
from .theme import c as tc
from .voice_tab import PILL_SPACE

MODES = {
    "all": ("fa6s.users", "Bütün sesler", "Sen + karşıdan gelenler + soundboard"),
    "mic": ("fa6s.microphone", "Sadece benim sesim", "Karşının duyduğu haliyle, efektli"),
    "others": ("fa6s.headphones", "Mikrofonum hariç", "Karşıdan gelenler, oyun, müzik, soundboard"),
}


def recordings_dir() -> Path:
    """Music\\Voice Beat: outside the app folder, which is wiped on every rebuild."""
    base = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.MusicLocation)
    return Path(base or Path.home()) / "Voice Beat"


def clock(seconds: float) -> str:
    s = int(seconds)
    return f"{s // 3600}:{s // 60 % 60:02d}:{s % 60:02d}" if s >= 3600 else f"{s // 60:02d}:{s % 60:02d}"


class RecordingsTab(QWidget):
    toggle_clicked = pyqtSignal()
    mode_changed = pyqtSignal(str)
    add_to_soundboard = pyqtSignal(str)

    def __init__(self, mode: str, parent=None):
        super().__init__(parent)
        self.setObjectName("Page")
        self._query = ""
        self._combo = ""
        self._recording = False
        root = QVBoxLayout(self); root.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea(); scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        inner = QWidget()
        lay = QVBoxLayout(inner); lay.setContentsMargins(20, 12, 20, PILL_SPACE); lay.setSpacing(12)

        head = QHBoxLayout()
        title = QLabel(T("Kayıtlar")); title.setObjectName("SectionTitle")
        folder = QPushButton("  " + T("Klasörü aç")); folder.setObjectName("GhostBtn")
        folder.setIcon(icon("fa6s.folder-open", tc("icon_strong")))
        folder.setCursor(Qt.CursorShape.PointingHandCursor)
        folder.clicked.connect(self._open_folder)
        head.addWidget(title); head.addStretch(); head.addWidget(folder)
        lay.addLayout(head)

        modes = QHBoxLayout(); modes.setSpacing(10)
        self._modes = QButtonGroup(self)
        for i, (key, (ic, label, desc)) in enumerate(MODES.items()):
            b = QPushButton(); b.setObjectName("ModeCard")
            b.setCheckable(True); b.setChecked(key == mode)
            b.setMinimumHeight(92)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            v = QVBoxLayout(b); v.setContentsMargins(16, 12, 12, 12); v.setSpacing(3)
            pic = QLabel(); pic.setPixmap(icon(ic, "#ff6a00").pixmap(18, 18))
            name = QLabel(T(label)); name.setObjectName("CardTitle")
            sub = QLabel(T(desc)); sub.setObjectName("Muted"); sub.setWordWrap(True)
            for w in (pic, name, sub):
                w.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
                v.addWidget(w)
            b.clicked.connect(lambda _, k=key: self.mode_changed.emit(k))
            self._modes.addButton(b, i)
            modes.addWidget(b, 1)
        lay.addLayout(modes)

        row = QHBoxLayout(); row.setSpacing(14)
        self._btn = QPushButton(); self._btn.setObjectName("PrimaryBtn")
        self._btn.setMinimumWidth(190)
        self._btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn.clicked.connect(self.toggle_clicked.emit)
        self._hint = QLabel(); self._hint.setObjectName("Hint"); self._hint.setWordWrap(True)
        row.addWidget(self._btn); row.addWidget(self._hint, 1)
        lay.addLayout(row)
        lay.addSpacing(6)

        self._list = QVBoxLayout(); self._list.setSpacing(8)
        lay.addLayout(self._list)
        lay.addStretch()
        scroll.setWidget(inner)
        root.addWidget(scroll)
        self.set_recording(False)
        self.refresh()

    # ── state

    def set_shortcut(self, combo: str):
        self._combo = combo
        self._hint.setText(
            (T("Kısayol: {key}  ·  oyundayken de çalışır.", key=combo.upper()) if combo
             else T("Kısayol yok — Ayarlar → Kısayollar'dan atayabilirsin."))
            + "  " + T("Başkalarını kaydedeceksen haberleri olsun."))

    def set_recording(self, on: bool):
        self._recording = on
        for b in self._modes.buttons():
            b.setEnabled(not on)          # the mode is fixed while a recording runs
        self._btn.setIcon(icon("fa6s.stop" if on else "fa6s.circle", tc("primary_text")))
        self._btn.setIconSize(QSize(12, 12))
        self.set_elapsed(0)

    def set_elapsed(self, seconds: float):
        text = "  " + (T("Durdur  {time}", time=clock(seconds)) if self._recording else T("Kaydı başlat"))
        if text != self._btn.text():
            self._btn.setText(text)

    # ── list

    def showEvent(self, e):
        super().showEvent(e)
        self.refresh()

    def filter_text(self, text: str):
        self._query = text.strip().lower()
        self.refresh()

    def refresh(self):
        while self._list.count():
            w = self._list.takeAt(0).widget()
            if w:
                w.hide(); w.deleteLater()
        files = []
        for p in recordings_dir().glob("VoiceBeat_*.mp3"):
            try:
                files.append((p.stat().st_mtime, p, p.stat().st_size))
            except OSError:
                pass
        shown = 0
        for mtime, p, size in sorted(files, reverse=True):
            row = self._row(p, mtime, size)
            if row is not None:
                self._list.addWidget(row)
                shown += 1
        if not shown:
            empty = QLabel(T("Henüz kayıt yok.") if not self._query else T("Eşleşen kayıt yok."))
            empty.setObjectName("Muted")
            self._list.addWidget(empty)

    def _row(self, path: Path, mtime: float, size: int) -> QFrame | None:
        mode = path.stem.split("_")[3] if path.stem.count("_") >= 3 else ""
        label = T(MODES[mode][1]) if mode in MODES else path.stem
        when = f"{datetime.fromtimestamp(mtime):%d.%m.%Y  %H:%M}"
        if self._query and self._query not in f"{label} {when} {path.stem}".lower():
            return None
        try:
            length = clock(sf.info(str(path)).duration)
        except Exception:
            return None                   # still being written, or not a readable recording
        card = QFrame(); card.setObjectName("Card")
        h = QHBoxLayout(card); h.setContentsMargins(16, 10, 10, 10); h.setSpacing(6)
        col = QVBoxLayout(); col.setSpacing(1)
        t = QLabel(label); t.setObjectName("CardTitle")
        s = QLabel(f"{when}  ·  {length}  ·  {size / 1e6:.1f} MB"); s.setObjectName("Muted")
        col.addWidget(t); col.addWidget(s)
        h.addLayout(col, 1)
        for ic, tip, fn in (
                ("fa6s.play", "Dinle", lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))),
                ("fa6s.table-cells-large", "Soundboard'a ekle", lambda: self.add_to_soundboard.emit(str(path))),
                ("fa6s.folder", "Klasörde göster",
                 lambda: subprocess.Popen(f'explorer /select,"{path}"')),
                ("fa6s.trash", "Sil", lambda: self._delete(path))):
            b = QPushButton(); b.setObjectName("TopIconBtn")
            b.setIcon(icon(ic, "#ef4444" if ic == "fa6s.trash" else tc("icon_strong")))
            b.setIconSize(QSize(15, 15)); b.setFixedSize(34, 34)
            b.setToolTip(T(tip)); b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(lambda _, f=fn: f())
            h.addWidget(b)
        return card

    def _open_folder(self):
        recordings_dir().mkdir(parents=True, exist_ok=True)
        os.startfile(recordings_dir())

    def _delete(self, path: Path):
        ask = QMessageBox.question(self, T("Kaydı sil"),
                                   T("“{name}” Geri Dönüşüm Kutusu'na taşınsın mı?", name=path.name))
        if ask != QMessageBox.StandardButton.Yes:
            return
        ok = QFile.moveToTrash(str(path))
        if not (ok[0] if isinstance(ok, tuple) else ok):
            QMessageBox.warning(self, T("Kaydı sil"), T("Dosya silinemedi; başka bir programda açık olabilir."))
        self.refresh()
