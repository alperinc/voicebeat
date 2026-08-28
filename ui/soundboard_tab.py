import os

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QPushButton, QLabel, QFileDialog, QScrollArea,
    QFrame, QDialog, QLineEdit,
)
from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QFont

from audio.soundboard import SoundboardPlayer


class _KeybindDialog(QDialog):
    def __init__(self, current: str | None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Kısayol Ata")
        self.setFixedSize(320, 140)
        layout = QVBoxLayout(self)
        layout.setSpacing(14)
        layout.addWidget(QLabel("Kısayol gir (örn: num7 · f5 · ctrl+1):"))
        self._inp = QLineEdit(current or "")
        self._inp.setPlaceholderText("buraya yaz…")
        layout.addWidget(self._inp)
        row = QHBoxLayout()
        clear_btn = QPushButton("Temizle")
        ok_btn    = QPushButton("Tamam")
        ok_btn.setDefault(True)
        clear_btn.clicked.connect(self._inp.clear)
        ok_btn.clicked.connect(self.accept)
        row.addWidget(clear_btn)
        row.addWidget(ok_btn)
        layout.addLayout(row)

    def key(self) -> str | None:
        v = self._inp.text().strip()
        return v or None


class _SoundCard(QFrame):
    toggle_clicked  = pyqtSignal(str)
    remove_clicked  = pyqtSignal(str)
    keybind_clicked = pyqtSignal(str)

    def __init__(self, sound_id: str, name: str, key: str | None, parent=None):
        super().__init__(parent)
        self.sound_id  = sound_id
        self._key      = key
        self._playing  = False
        self.setFixedSize(148, 128)
        self._build(name)

    def _build(self, name: str):
        self.setStyleSheet("""
            QFrame {
                background:#1a1a1a;
                border:1px solid #2e2e2e;
                border-radius:12px;
            }
            QFrame:hover { border-color:#484848; background:#202020; }
        """)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(5)

        self._play_btn = QPushButton("▶")
        self._play_btn.setFixedHeight(54)
        self._play_btn.clicked.connect(lambda: self.toggle_clicked.emit(self.sound_id))
        self._set_play_style(False)

        short = name[:15] + "…" if len(name) > 15 else name
        name_lbl = QLabel(short)
        name_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        name_lbl.setStyleSheet(
            "color:#bbb; font-size:10px; background:transparent; border:none;"
        )

        btn_row = QHBoxLayout()
        btn_row.setSpacing(5)

        self._key_btn = QPushButton(self._key or "+ key")
        self._key_btn.setFixedHeight(22)
        self._key_btn.setStyleSheet("""
            QPushButton {
                background:#252525; border:1px solid #3a3a3a;
                border-radius:4px; color:#888; font-size:9px; padding:2px 5px;
            }
            QPushButton:hover { background:#2e2e2e; }
        """)
        self._key_btn.clicked.connect(lambda: self.keybind_clicked.emit(self.sound_id))

        rm = QPushButton("✕")
        rm.setFixedSize(22, 22)
        rm.setStyleSheet("""
            QPushButton { background:transparent; border:none; color:#555; font-size:10px; }
            QPushButton:hover { color:#ff4444; }
        """)
        rm.clicked.connect(lambda: self.remove_clicked.emit(self.sound_id))

        btn_row.addWidget(self._key_btn, 1)
        btn_row.addWidget(rm)

        layout.addWidget(self._play_btn)
        layout.addWidget(name_lbl)
        layout.addLayout(btn_row)

    def set_playing(self, playing: bool):
        if self._playing == playing:
            return
        self._playing = playing
        self._set_play_style(playing)

    def _set_play_style(self, playing: bool):
        if playing:
            self._play_btn.setText("■")
            self._play_btn.setStyleSheet("""
                QPushButton {
                    background:#ff444422;
                    border:1px solid #ff4444;
                    border-radius:8px;
                    color:#ff4444;
                    font-size:22px;
                }
                QPushButton:hover  { background:#ff444433; }
            """)
        else:
            self._play_btn.setText("▶")
            self._play_btn.setStyleSheet("""
                QPushButton {
                    background:#00d4ff1a;
                    border:1px solid #00d4ff44;
                    border-radius:8px;
                    color:#00d4ff;
                    font-size:22px;
                }
                QPushButton:hover  { background:#00d4ff33; }
                QPushButton:pressed { background:#00d4ff55; }
            """)

    def update_key(self, key: str | None):
        self._key = key
        self._key_btn.setText(key or "+ key")


class SoundboardTab(QWidget):
    def __init__(self, player: SoundboardPlayer, parent=None):
        super().__init__(parent)
        self._player  = player
        self._cards: dict[str, _SoundCard] = {}
        self._hotkey_handles: list = []
        self._setup_ui()
        self._player.restore()
        for sid, info in self._player.all_sounds().items():
            self._add_card(sid, info["name"], info["key"])
        self._bind_hotkeys()

        # poll playing state to update button icons
        self._poll = QTimer(self)
        self._poll.setInterval(100)
        self._poll.timeout.connect(self._sync_playing_states)
        self._poll.start()

    # ------------------------------------------------------------------ setup

    def _setup_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 24)

        header = QHBoxLayout()
        title = QLabel("Soundboard")
        title.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        title.setStyleSheet("color:#fff;")

        add_btn = QPushButton("  +  Ses Ekle")
        add_btn.setStyleSheet("""
            QPushButton {
                background:#00d4ff1a; border:1px solid #00d4ff;
                border-radius:7px; color:#00d4ff;
                padding:8px 18px; font-weight:700;
            }
            QPushButton:hover { background:#00d4ff33; }
        """)
        add_btn.clicked.connect(self._add_sound_dialog)

        header.addWidget(title)
        header.addStretch()
        header.addWidget(add_btn)
        root.addLayout(header)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        self._grid_widget = QWidget()
        self._grid = QGridLayout(self._grid_widget)
        self._grid.setSpacing(14)
        self._grid.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        scroll.setWidget(self._grid_widget)
        root.addWidget(scroll)

    # ----------------------------------------------------------------- actions

    def _add_sound_dialog(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Ses Dosyası Seç", "",
            "Audio Files (*.mp3 *.wav *.ogg *.flac);;All Files (*)"
        )
        if path:
            self._load_and_add(path)

    def _load_and_add(self, path: str, name: str | None = None,
                      key: str | None = None, sound_id: str | None = None):
        ok, result = self._player.load(path, name, key, sound_id)
        if not ok:
            return
        sid = result
        info = self._player.all_sounds()[sid]
        self._add_card(sid, info["name"], info["key"])
        self._player.save()

    def _add_card(self, sound_id: str, name: str, key: str | None):
        card = _SoundCard(sound_id, name, key)
        card.toggle_clicked.connect(self._toggle)
        card.remove_clicked.connect(self._remove)
        card.keybind_clicked.connect(self._set_keybind)
        self._cards[sound_id] = card
        self._rebuild_grid()

    def _toggle(self, sound_id: str):
        self._player.toggle(sound_id)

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
        current = self._cards[sound_id]._key if sound_id in self._cards else None
        dlg = _KeybindDialog(current, self)
        if dlg.exec():
            k = dlg.key()
            self._player.set_keybind(sound_id, k)
            if sound_id in self._cards:
                self._cards[sound_id].update_key(k)
            self._bind_hotkeys()
            self._player.save()

    def _rebuild_grid(self):
        for i, (_, card) in enumerate(self._cards.items()):
            self._grid.addWidget(card, i // 5, i % 5)

    def _bind_hotkeys(self):
        try:
            import keyboard
            for h in self._hotkey_handles:
                try: keyboard.remove_hotkey(h)
                except Exception: pass
            self._hotkey_handles.clear()
            for sid, info in self._player.all_sounds().items():
                if info["key"]:
                    try:
                        h = keyboard.add_hotkey(
                            info["key"], self._player.toggle, args=(sid,)
                        )
                        self._hotkey_handles.append(h)
                    except Exception:
                        pass
        except ImportError:
            pass
