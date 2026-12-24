from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtWidgets import (
    QMessageBox,
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QFileDialog, QScrollArea, QMenu,
    QMessageBox,
)

from audio.soundboard import SoundboardPlayer
from .i18n import T
from .icons import icon
from .theme import c as tc
from .voice_tab import PILL_SPACE
from .widgets import AddTile, Banner, FlowGrid, HotkeyDialog, SoundTile



class SoundboardTab(QWidget):
    _hotkey_fired = pyqtSignal(str)   # keyboard-thread → Qt-thread
    def __init__(self, player: SoundboardPlayer, parent=None):
        super().__init__(parent)
        self.setObjectName("Page")
        self._player = player
        self._tiles: dict[str, SoundTile] = {}
        self._hotkey_handles: list = []
        self._hotkey_fired.connect(self._player.toggle)
        self._query = ""
        self._build()
        self._player.restore()
        for sid, info in self._player.all_sounds().items():
            self._add_tile(sid, info["name"], info["key"])
        self._bind_hotkeys()
        self._refilter()

        self._poll = QTimer(self)
        self._poll.setInterval(100)
        self._poll.timeout.connect(self._sync_playing)
        self._poll.start()

    def _build(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        inner = QWidget()
        lay = QVBoxLayout(inner)
        lay.setContentsMargins(20, 4, 20, PILL_SPACE)
        lay.setSpacing(0)

        hero = Banner("soundboard", 190, ("#ff2d55", "#b4126b", "#3b0a63", "#120a24"), themed=False)
        hl = QVBoxLayout(hero)
        hl.setContentsMargins(34, 26, 34, 26)
        k = QLabel("SOUNDBOARD"); k.setObjectName("BannerKicker")
        k.setStyleSheet("color: rgba(255,255,255,200);")
        hl.addWidget(k)
        hl.setSpacing(2)
        bottom = QHBoxLayout(); bottom.setSpacing(8)
        title = QLabel(T("Ses Panom")); title.setObjectName("BannerTitle")
        title.setStyleSheet("color: #ffffff;")
        self._sub = QLabel(); self._sub.setObjectName("BannerSub")
        self._sub.setStyleSheet("color: rgba(255,255,255,200);")
        tcol = QVBoxLayout(); tcol.setSpacing(0)
        tcol.addWidget(title); tcol.addWidget(self._sub)
        up = QPushButton("  " + T("Ses Yükle")); up.setObjectName("DarkBtn")
        up.setIcon(icon("fa6s.upload", tc("dark_btn_text")))
        up.setCursor(Qt.CursorShape.PointingHandCursor)
        up.clicked.connect(self.add_sounds)
        stop = QPushButton("  " + T("Tümünü Durdur")); stop.setObjectName("DarkBtn")
        stop.setIcon(icon("fa6s.stop", tc("dark_btn_text")))
        stop.setCursor(Qt.CursorShape.PointingHandCursor)
        stop.clicked.connect(lambda: self._player.stop())
        hl.addLayout(tcol)
        hl.addStretch()
        bottom.addWidget(up, 0, Qt.AlignmentFlag.AlignBottom)
        bottom.addWidget(stop, 0, Qt.AlignmentFlag.AlignBottom)
        bottom.addStretch()
        hl.addLayout(bottom)
        lay.addWidget(hero)
        lay.addSpacing(24)

        self._grid = FlowGrid(SoundTile.W, spacing=8)
        self._add = AddTile()
        self._add.clicked.connect(self.add_sounds)
        lay.addWidget(self._grid)
        hint = QLabel(T("Sol tık: çal / durdur  ·  Sağ tık: kısayol, yeniden adlandır, kaldır  ·  "
                        "Sesler sanal kabloya ve kulaklığına ayrı ses seviyeleriyle gider (sağ panel)."))
        hint.setObjectName("Hint"); hint.setWordWrap(True)
        lay.addSpacing(14)
        lay.addWidget(hint)
        lay.addStretch()
        scroll.setWidget(inner)
        root.addWidget(scroll)

    # ── tiles

    def _add_tile(self, sid: str, name: str, key: str | None):
        t = SoundTile(sid, name, key)
        t.play_clicked.connect(self._player.toggle)
        t.key_clicked.connect(self._set_keybind)
        t.menu_requested.connect(self._menu)
        self._tiles[sid] = t

    def filter_text(self, text: str):
        self._query = text.strip().lower()
        self._refilter()

    def _refilter(self):
        tiles = [t for t in self._tiles.values() if not self._query or self._query in t.name.lower()]
        self._grid.set_items(tiles + [self._add], list(self._tiles.values()) + [self._add])
        n = len(self._tiles)
        self._sub.setText(T("{n} ses  ·  bilgisayarından istediğin sesi ekle", n=n) if n
                          else T("Henüz ses yok — bilgisayarından ses ekle"))

    def _sync_playing(self):
        for sid, t in self._tiles.items():
            t.set_playing(self._player.is_playing(sid))

    # ── actions

    def add_sounds(self):
        paths, _ = QFileDialog.getOpenFileNames(
            self, T("Ses Dosyası Seç"), "",
            f"{T('Ses Dosyaları')} (*.mp3 *.wav *.ogg *.flac);;{T('Tüm Dosyalar')} (*)")
        self.add_files(paths)

    def add_files(self, paths: list[str]) -> bool:
        failed = []
        for path in paths:
            ok, sid = self._player.load(path)
            if not ok:
                failed.append(path)
                continue
            info = self._player.all_sounds()[sid]
            self._add_tile(sid, info["name"], info["key"])
        if paths:
            self._player.save()
            self._refilter()
        if failed:
            QMessageBox.warning(self, T("Yüklenemedi"), T("Şu dosyalar açılamadı:") + "\n" + "\n".join(failed))
        return not failed

    def _menu(self, sid: str, pos):
        m = QMenu(self)
        m.addAction(icon("fa6s.play", tc("text2")), T("Çal / Durdur"), lambda: self._player.toggle(sid))
        m.addAction(icon("fa6s.keyboard", tc("text2")), T("Kısayol ata"), lambda: self._set_keybind(sid))
        m.addAction(icon("fa6s.pen", tc("text2")), T("Yeniden adlandır"), lambda: self._rename(sid))
        m.addSeparator()
        m.addAction(icon("fa6s.trash", "#ef4444"), T("Kaldır"), lambda: self._remove(sid))
        m.exec(pos)

    def _rename(self, sid: str):
        from PyQt6.QtWidgets import QInputDialog
        t = self._tiles.get(sid)
        if not t:
            return
        name, ok = QInputDialog.getText(self, T("Yeniden adlandır"), T("Ses adı:"), text=t.name)
        name = name.strip()
        if ok and name:
            self._player.rename(sid, name)
            t.name = name
            t.setToolTip(name)
            t.update()
            self._player.save()

    def _remove(self, sid: str):
        t = self._tiles.pop(sid, None)
        if t:
            t.hide()
            t.deleteLater()
        self._player.remove(sid)
        self._player.save()
        self._bind_hotkeys()
        self._refilter()

    def _set_keybind(self, sid: str):
        t = self._tiles.get(sid)
        if not t:
            return
        current = self._player.all_sounds()[sid]["key"]
        dlg = HotkeyDialog(T("“{name}” için kısayol", name=t.name), current, self)
        if dlg.exec() and dlg.result_key is not None:
            k = None if dlg.result_key is HotkeyDialog.CLEARED else dlg.result_key
            other = self._key_owner(k, sid) if k else None
            if other:
                QMessageBox.warning(self, T("Kısayol kullanımda"),
                                    T("“{key}” zaten “{name}” için kullanılıyor.", key=k.upper(), name=other))
                return
            self._player.set_keybind(sid, k)
            t.set_key(k)
            self._player.save()
            self._bind_hotkeys()

    def _key_owner(self, key: str, exclude_sid: str) -> str | None:
        """Name of the sound already using this key ("+" and "plus" count as the same key)."""
        try:
            import keyboard
            want = keyboard.parse_hotkey(key)
        except Exception:
            want = key.lower()
        for sid, info in self._player.all_sounds().items():
            if sid == exclude_sid or not info["key"]:
                continue
            try:
                same = keyboard.parse_hotkey(info["key"]) == want
            except Exception:
                same = info["key"].lower() == key.lower()
            if same:
                return info["name"]
        return None

    def _bind_hotkeys(self):
        try:
            import keyboard
        except ImportError:
            return
        for h in self._hotkey_handles:
            try:
                keyboard.remove_hotkey(h)
            except Exception:
                pass
        self._hotkey_handles.clear()
        for sid, info in self._player.all_sounds().items():
            if info["key"]:
                try:
                    self._hotkey_handles.append(
                        keyboard.add_hotkey(info["key"], lambda s=sid: self._hotkey_fired.emit(s)))
                except Exception as exc:
                    print(f"soundboard kısayolu {info['key']!r} kaydedilemedi: {exc}")

    def unbind_hotkeys(self):
        try:
            import keyboard
            for h in self._hotkey_handles:
                keyboard.remove_hotkey(h)
        except Exception:
            pass
        self._hotkey_handles.clear()
