from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QPushButton, QLabel, QFileDialog, QScrollArea,
    QFrame, QDialog, QLineEdit, QSlider,
)
from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QFont

from audio.soundboard import SoundboardPlayer

COLUMNS = 4


class _KeybindDialog(QDialog):
    def __init__(self, current: str | None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Kısayol Ata")
        self.setFixedSize(360, 170)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(22, 20, 22, 20)
        lay.setSpacing(10)
        title = QLabel("Kısayol Tuşu"); title.setObjectName("PanelTitle")
        hint = QLabel("Örn: num7 · f5 · ctrl+1"); hint.setObjectName("PageSubtitle")
        self._inp = QLineEdit(current or "")
        self._inp.setPlaceholderText("Tuş kombinasyonu yaz…")
        row = QHBoxLayout()
        clear_btn = QPushButton("Temizle"); clear_btn.setObjectName("GhostBtn")
        ok_btn = QPushButton("Kaydet"); ok_btn.setObjectName("PrimaryBtn")
        ok_btn.setDefault(True)
        clear_btn.clicked.connect(self._inp.clear)
        ok_btn.clicked.connect(self.accept)
        row.addStretch()
        row.addWidget(clear_btn)
        row.addWidget(ok_btn)
        lay.addWidget(title)
        lay.addWidget(hint)
        lay.addWidget(self._inp)
        lay.addLayout(row)

    def key(self) -> str | None:
        return self._inp.text().strip() or None


class _SoundCard(QFrame):
    toggle_clicked  = pyqtSignal(str)
    remove_clicked  = pyqtSignal(str)
    keybind_clicked = pyqtSignal(str)

    def __init__(self, sound_id: str, name: str, key: str | None, parent=None):
        super().__init__(parent)
        self.sound_id = sound_id
        self._key = key
        self._playing = None
        self.setFixedSize(176, 156)
        self._build(name)
        self.set_playing(False)

    def _build(self, name: str):
        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 12, 12, 12)
        lay.setSpacing(0)

        top = QHBoxLayout()
        self._play_btn = QPushButton()
        self._play_btn.setFixedSize(46, 46)
        self._play_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._play_btn.clicked.connect(lambda: self.toggle_clicked.emit(self.sound_id))
        rm = QPushButton("✕")
        rm.setFixedSize(24, 24)
        rm.setCursor(Qt.CursorShape.PointingHandCursor)
        rm.setToolTip("Kaldır")
        rm.setStyleSheet("""
            QPushButton { background:transparent; border:none; color:#4b5563; font-size:11px; padding:0; }
            QPushButton:hover { color:#ef4444; }
        """)
        rm.clicked.connect(lambda: self.remove_clicked.emit(self.sound_id))
        top.addWidget(self._play_btn)
        top.addStretch()
        top.addWidget(rm, 0, Qt.AlignmentFlag.AlignTop)

        name_lbl = QLabel(name)
        name_lbl.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        name_lbl.setStyleSheet("color:#e5e7eb;")
        name_lbl.setToolTip(name)
        name_lbl.setText(name_lbl.fontMetrics().elidedText(name, Qt.TextElideMode.ElideRight, 148))

        self._state_lbl = QLabel()

        self._key_btn = QPushButton()
        self._key_btn.setFixedHeight(24)
        self._key_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._key_btn.setToolTip("Kısayol ata")
        self._key_btn.clicked.connect(lambda: self.keybind_clicked.emit(self.sound_id))
        self.update_key(self._key)

        bottom = QHBoxLayout()
        bottom.addWidget(self._state_lbl)
        bottom.addStretch()
        bottom.addWidget(self._key_btn)

        lay.addLayout(top)
        lay.addStretch()
        lay.addWidget(name_lbl)
        lay.addSpacing(8)
        lay.addLayout(bottom)

    def set_playing(self, playing: bool):
        if self._playing == playing:
            return
        self._playing = playing
        if playing:
            self.setStyleSheet("""
                QFrame { background:rgba(239,68,68,15); border:1.5px solid #ef4444; border-radius:14px; }
                QLabel { border:none; background:transparent; }
            """)
            self._play_btn.setText("■")
            self._play_btn.setStyleSheet("""
                QPushButton { background:#ef4444; border:none; border-radius:23px; color:white; font-size:16px; padding:0; }
                QPushButton:hover { background:#f05252; }
            """)
            self._state_lbl.setText("● Çalıyor")
            self._state_lbl.setStyleSheet("color:#ef4444; font-size:10px; font-weight:700;")
        else:
            self.setStyleSheet("""
                QFrame { background:#11141a; border:1px solid #1f2430; border-radius:14px; }
                QFrame:hover { border-color:#2f3644; }
                QLabel { border:none; background:transparent; }
            """)
            self._play_btn.setText("▶")
            self._play_btn.setStyleSheet("""
                QPushButton { background:rgba(124,92,255,34); border:none; border-radius:23px; color:#b4a3ff; font-size:16px; padding:0 0 0 3px; }
                QPushButton:hover { background:#7c5cff; color:white; }
            """)
            self._state_lbl.setText("Hazır")
            self._state_lbl.setStyleSheet("color:#4b5563; font-size:10px; font-weight:600;")

    def update_key(self, key: str | None):
        self._key = key
        self._key_btn.setText(key if key else "+ Kısayol")
        color = "#e5e7eb" if key else "#6b7280"
        self._key_btn.setStyleSheet(f"""
            QPushButton {{ background:#161a22; border:1px solid #262c38; border-radius:6px;
                          color:{color}; font-size:10px; font-weight:600; padding:2px 8px; }}
            QPushButton:hover {{ border-color:#7c5cff; color:#ffffff; }}
        """)


class SoundboardTab(QWidget):
    volume_changed = pyqtSignal(int)

    def __init__(self, player: SoundboardPlayer, volume: int = 85, parent=None):
        super().__init__(parent)
        self._player = player
        self._initial_volume = volume
        self._cards: dict[str, _SoundCard] = {}
        self._hotkey_handles: list = []
        self._setup_ui()
        self._player.restore()
        for sid, info in self._player.all_sounds().items():
            self._add_card(sid, info["name"], info["key"])
        self._bind_hotkeys()
        self._rebuild_grid()

        self._poll = QTimer(self)
        self._poll.setInterval(100)
        self._poll.timeout.connect(self._sync_playing_states)
        self._poll.start()

    def _setup_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(32, 28, 32, 20)
        root.setSpacing(0)

        head = QHBoxLayout()
        titles = QVBoxLayout()
        titles.setSpacing(4)
        t = QLabel("Soundboard"); t.setObjectName("PageTitle")
        self._subtitle = QLabel(); self._subtitle.setObjectName("PageSubtitle")
        titles.addWidget(t)
        titles.addWidget(self._subtitle)

        stop_btn = QPushButton("■  Tümünü Durdur")
        stop_btn.setObjectName("GhostBtn")
        stop_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        stop_btn.clicked.connect(lambda: self._player.stop())
        add_btn = QPushButton("+  Ses Ekle")
        add_btn.setObjectName("PrimaryBtn")
        add_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        add_btn.clicked.connect(self._add_sound_dialog)

        vol_lbl = QLabel("🔊"); vol_lbl.setStyleSheet("color:#6b7280;")
        vol_lbl.setToolTip("Soundboard ses seviyesi (karşı taraf için)")
        self.volume_slider = QSlider(Qt.Orientation.Horizontal)
        self.volume_slider.setRange(0, 150)
        self.volume_slider.setValue(self._initial_volume)
        self.volume_slider.setFixedWidth(130)
        self.volume_slider.setToolTip(vol_lbl.toolTip())
        vol_val = QLabel(f"{self._initial_volume}%"); vol_val.setObjectName("SliderValue")
        vol_val.setFixedSize(46, 22)
        vol_val.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.volume_slider.valueChanged.connect(lambda v: vol_val.setText(f"{v}%"))
        self.volume_slider.valueChanged.connect(self.volume_changed.emit)

        head.addLayout(titles)
        head.addStretch()
        head.addWidget(vol_lbl)
        head.addWidget(self.volume_slider)
        head.addWidget(vol_val)
        head.addSpacing(16)
        head.addWidget(stop_btn)
        head.addSpacing(8)
        head.addWidget(add_btn)
        root.addLayout(head)
        root.addSpacing(24)

        self._empty = QFrame()
        self._empty.setStyleSheet(
            "QFrame { border:1.5px dashed #262c38; border-radius:16px; background:transparent; }"
            "QLabel { border:none; }")
        el = QVBoxLayout(self._empty)
        el.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon = QLabel("🎵"); icon.setFont(QFont("Segoe UI Emoji", 30))
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        et = QLabel("Henüz ses eklenmedi"); et.setObjectName("PanelTitle")
        et.setAlignment(Qt.AlignmentFlag.AlignCenter)
        es = QLabel("MP3, WAV, OGG veya FLAC dosyası ekle ve bir kısayol ata.")
        es.setObjectName("PageSubtitle"); es.setAlignment(Qt.AlignmentFlag.AlignCenter)
        eb = QPushButton("+  İlk Sesini Ekle"); eb.setObjectName("PrimaryBtn")
        eb.setCursor(Qt.CursorShape.PointingHandCursor)
        eb.clicked.connect(self._add_sound_dialog)
        el.addWidget(icon)
        el.addSpacing(6)
        el.addWidget(et)
        el.addWidget(es)
        el.addSpacing(14)
        el.addWidget(eb, 0, Qt.AlignmentFlag.AlignCenter)
        root.addWidget(self._empty, 1)

        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        grid_widget = QWidget()
        self._grid = QGridLayout(grid_widget)
        self._grid.setContentsMargins(0, 0, 0, 0)
        self._grid.setSpacing(14)
        self._grid.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        self._scroll.setWidget(grid_widget)
        root.addWidget(self._scroll, 1)

    # ── actions

    def _add_sound_dialog(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Ses Dosyası Seç", "",
            "Ses Dosyaları (*.mp3 *.wav *.ogg *.flac);;Tüm Dosyalar (*)")
        if not path:
            return
        ok, sid = self._player.load(path)
        if not ok:
            return
        info = self._player.all_sounds()[sid]
        self._add_card(sid, info["name"], info["key"])
        self._rebuild_grid()
        self._player.save()

    def _add_card(self, sound_id: str, name: str, key: str | None):
        card = _SoundCard(sound_id, name, key)
        card.toggle_clicked.connect(self._player.toggle)
        card.remove_clicked.connect(self._remove)
        card.keybind_clicked.connect(self._set_keybind)
        self._cards[sound_id] = card

    def _sync_playing_states(self):
        for sid, card in self._cards.items():
            card.set_playing(self._player.is_playing(sid))

    def _remove(self, sound_id: str):
        card = self._cards.pop(sound_id, None)
        if card:
            self._grid.removeWidget(card)
            card.deleteLater()
        self._player.remove(sound_id)
        self._rebuild_grid()
        self._bind_hotkeys()
        self._player.save()

    def _set_keybind(self, sound_id: str):
        card = self._cards.get(sound_id)
        dlg = _KeybindDialog(card._key if card else None, self)
        if dlg.exec():
            k = dlg.key()
            self._player.set_keybind(sound_id, k)
            if card:
                card.update_key(k)
            self._bind_hotkeys()
            self._player.save()

    def _rebuild_grid(self):
        for i, card in enumerate(self._cards.values()):
            self._grid.addWidget(card, i // COLUMNS, i % COLUMNS)
        n = len(self._cards)
        self._empty.setVisible(n == 0)
        self._scroll.setVisible(n > 0)
        self._subtitle.setText(
            f"{n} ses  ·  Tıkla veya kısayola bas: çal / durdur" if n
            else "Seslerin hem kulaklığına hem sanal kabloya gider.")

    def _bind_hotkeys(self):
        try:
            import keyboard
        except ImportError:
            return
        for h in self._hotkey_handles:
            try: keyboard.remove_hotkey(h)
            except Exception: pass
        self._hotkey_handles.clear()
        for sid, info in self._player.all_sounds().items():
            if info["key"]:
                try:
                    self._hotkey_handles.append(
                        keyboard.add_hotkey(info["key"], self._player.toggle, args=(sid,)))
                except Exception:
                    pass
