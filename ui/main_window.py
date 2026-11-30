import math

import sounddevice as sd
from PyQt6.QtCore import Qt, QTimer, QObject, QSize, QRectF, pyqtSignal
from PyQt6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPen, QAction
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QComboBox, QFrame,
    QStackedWidget, QMessageBox, QButtonGroup, QLineEdit, QGraphicsDropShadowEffect,
)

from audio.engine import AudioEngine
from audio.settings import Settings
from audio.soundboard import SoundboardPlayer
from audio.voices import build_voice
from .i18n import T, help_text, set_language
from .icons import ACCENT, BRAND, brand, icon, voice_icon_name
from .settings_tab import SettingsTab
from .side_panel import SidePanel
from .soundboard_tab import SoundboardTab
from .style import app_style, repolish
from .voice_tab import VoiceTab
from .widgets import LevelDots

PAGES = (("fa6s.microphone-lines", "Sesler"), ("fa6s.table-cells-large", "Soundboard"), ("fa6s.gear", "Ayarlar"))

class _HotkeyBridge(QObject):
    # keyboard-library callbacks run on its own thread; a signal hops them to the Qt thread
    fired = pyqtSignal(str)


# ── left icon rail ───────────────────────────────────────────────────────────

class _Rail(QFrame):
    page_changed = pyqtSignal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("Rail")
        self.setFixedWidth(72)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 16, 14, 14)
        lay.setSpacing(8)
        logo = QLabel()
        pm = brand("vb_icon.png")
        if not pm.isNull():
            logo.setPixmap(pm.scaled(40, 30, Qt.AspectRatioMode.KeepAspectRatio,
                                     Qt.TransformationMode.SmoothTransformation))
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo.setFixedHeight(40)
        lay.addWidget(logo)
        lay.addSpacing(14)
        self._group = QButtonGroup(self)
        for i, (ic, tip) in enumerate(PAGES):
            b = QPushButton(); b.setObjectName("RailBtn")
            b.setIcon(icon(ic, "#a1a1aa", on="#ffffff"))
            b.setIconSize(QSize(20, 20))
            b.setFixedSize(44, 44)
            b.setCheckable(True)
            b.setToolTip(T(tip))
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(lambda _, idx=i: self.page_changed.emit(idx))
            self._group.addButton(b, i)
            lay.addWidget(b, 0, Qt.AlignmentFlag.AlignHCenter)
        self._group.button(0).setChecked(True)
        lay.addStretch()
        ver = QLabel("v2.0"); ver.setObjectName("RailVersion")
        ver.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(ver)

    def select(self, idx: int):
        self._group.button(idx).setChecked(True)


# ── top bar ──────────────────────────────────────────────────────────────────

class _TopBar(QFrame):
    help_clicked = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("TopBar")
        self.setFixedHeight(64)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(20, 12, 20, 8)
        lay.setSpacing(10)
        self.search = QLineEdit(); self.search.setObjectName("Search")
        self.search.setPlaceholderText(T("Voice Beat'te ara…"))
        self.search.setFixedWidth(360)
        self.search.setClearButtonEnabled(True)
        self.search.addAction(icon("fa6s.magnifying-glass", "#8b8b94"), QLineEdit.ActionPosition.LeadingPosition)
        wm = QLabel()
        pm = brand("wordmark.png")
        if not pm.isNull():
            wm.setPixmap(pm.scaledToHeight(18, Qt.TransformationMode.SmoothTransformation))
        help_btn = QPushButton(); help_btn.setObjectName("TopIconBtn")
        help_btn.setIcon(icon("fa6s.circle-question", "#a1a1aa")); help_btn.setIconSize(QSize(18, 18))
        help_btn.setFixedSize(36, 36); help_btn.setToolTip(T("Kurulum yardımı"))
        help_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        help_btn.clicked.connect(self.help_clicked.emit)
        lay.addWidget(self.search)
        lay.addStretch()
        lay.addWidget(wm)
        lay.addSpacing(12)
        lay.addWidget(help_btn)


# ── floating control pill ────────────────────────────────────────────────────

class _ControlPill(QWidget):
    power_clicked = pyqtSignal()
    mic_clicked = pyqtSignal()
    ear_clicked = pyqtSignal()
    mute_clicked = pyqtSignal()
    W, H = 290, 100

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(self.W, self.H)

        def small(name, tip, ic, on_color, sig, obj="PillBtn"):
            b = QPushButton(self); b.setObjectName(obj)
            b.setFixedSize(44, 44)
            b.setIcon(icon(ic, "#d4d4d8", on=on_color)); b.setIconSize(QSize(18, 18))
            b.setToolTip(T(tip))
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(sig.emit)
            return b

        self.power = small("power", "Sesi başlat / durdur", "fa6s.power-off", "#ff8a3d", self.power_clicked, "PowerBtn")
        self.power.setCheckable(True)
        self.mic = QPushButton(self); self.mic.setObjectName("MicBtn")
        self.mic.setFixedSize(84, 84)
        self.mic.setIcon(icon("fa6s.microphone", "#ffffff")); self.mic.setIconSize(QSize(32, 32))
        self.mic.setToolTip(T("Ses değiştiriciyi aç / kapat"))
        self.mic.setCursor(Qt.CursorShape.PointingHandCursor)
        self.mic.clicked.connect(self.mic_clicked.emit)
        self._glow = QGraphicsDropShadowEffect(self.mic)
        self._glow.setColor(QColor(255, 106, 0, 200)); self._glow.setBlurRadius(42); self._glow.setOffset(0, 0)
        self.mic.setGraphicsEffect(self._glow)
        self.ear = small("ear", "Kendimi duy (kulaklıktan dinle)", "fa6s.ear-listen", "#ff8a3d", self.ear_clicked)
        self.ear.setCheckable(True)
        self.mute = small("mute", "Mikrofonu sustur", "fa6s.microphone-slash", "#ef4444", self.mute_clicked)
        self.mute.setCheckable(True)
        self.mute.setProperty("danger", True)

        y = (self.H - 44) // 2
        self.power.move(18, y)
        self.mic.move(18 + 44 + 12, (self.H - 84) // 2)
        self.ear.move(18 + 44 + 12 + 84 + 12, y)
        self.mute.move(18 + 44 + 12 + 84 + 12 + 44 + 10, y)

    def set_state(self, running: bool, voice_on: bool, monitoring: bool, muted: bool):
        self.power.setChecked(running)
        self.power.setProperty("on", running); repolish(self.power)
        lit = running and voice_on
        self.mic.setProperty("on", lit); repolish(self.mic)
        self._glow.setEnabled(lit)
        self.mic.setToolTip(T("Ses değiştirici: AÇIK") if voice_on else T("Ses değiştirici: KAPALI"))
        self.ear.setChecked(monitoring)
        self.mute.setChecked(muted)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(4, (self.H - 64) / 2, self.W - 8, 64)
        path = QPainterPath(); path.addRoundedRect(r, 22, 22)
        p.fillPath(path, QColor(26, 26, 31, 245))
        p.setPen(QPen(QColor("#2e2e36"), 1)); p.drawPath(path)


class _Center(QWidget):
    """Top bar + page stack, with the control pill floating at the bottom."""

    def __init__(self, top: QWidget, stack: QWidget, pill: _ControlPill, parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        lay.addWidget(top)
        lay.addWidget(stack, 1)
        self._pill = pill
        pill.setParent(self)
        pill.raise_()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._pill.move((self.width() - self._pill.width()) // 2, self.height() - self._pill.height() - 10)
        self._pill.raise_()


# ── footer: devices ──────────────────────────────────────────────────────────

class _Footer(QFrame):
    input_changed = pyqtSignal()
    output_changed = pyqtSignal()
    monitor_changed = pyqtSignal()

    def __init__(self, engine: AudioEngine, settings: Settings, parent=None):
        super().__init__(parent)
        self.setObjectName("Footer")
        self.setFixedHeight(76)
        self._engine = engine
        self._settings = settings
        lay = QHBoxLayout(self)
        lay.setContentsMargins(20, 0, 20, 0)
        lay.setSpacing(14)

        status = QVBoxLayout(); status.setSpacing(3)
        self.status = QLabel(T("Kapalı")); self.status.setObjectName("StatusTitle")
        self.status_sub = QLabel(T("Başlatmak için güç tuşuna bas")); self.status_sub.setObjectName("StatusSub")
        self.meter = LevelDots(); self.meter.setFixedWidth(150)
        status.addStretch(); status.addWidget(self.status); status.addWidget(self.status_sub)
        status.addWidget(self.meter); status.addStretch()
        lay.addLayout(status)
        lay.addStretch()

        self.in_combo, self.out_combo, self.mon_combo = QComboBox(), QComboBox(), QComboBox()
        for caption, ic, combo in (("MİKROFON", "fa6s.microphone", self.in_combo),
                                   ("SANAL KABLO", "fa6s.plug", self.out_combo),
                                   ("KULAKLIK", "fa6s.headphones", self.mon_combo)):
            combo.setFixedWidth(230)
            col = QVBoxLayout(); col.setSpacing(5)
            cap = QHBoxLayout(); cap.setSpacing(5)
            ci = QLabel(); ci.setPixmap(icon(ic, "#6b6b74").pixmap(10, 10))
            cap.addWidget(ci); cap.addWidget(self._caption(T(caption))); cap.addStretch()
            col.addStretch(); col.addLayout(cap); col.addWidget(combo); col.addStretch()
            lay.addLayout(col)
        refresh = QPushButton(); refresh.setObjectName("FooterIconBtn")
        refresh.setIcon(icon("fa6s.rotate", "#d4d4d8")); refresh.setIconSize(QSize(15, 15))
        refresh.setFixedSize(36, 36)
        refresh.setToolTip(T("Cihazları yenile"))
        refresh.setCursor(Qt.CursorShape.PointingHandCursor)
        refresh.clicked.connect(lambda: self.refresh(use_saved=False))
        rc = QVBoxLayout(); rc.addStretch(); rc.addWidget(refresh); rc.addSpacing(14)
        lay.addLayout(rc)

        self.refresh(use_saved=True)
        self.in_combo.currentIndexChanged.connect(lambda _: self.input_changed.emit())
        self.out_combo.currentIndexChanged.connect(lambda _: self.output_changed.emit())
        self.mon_combo.currentIndexChanged.connect(lambda _: self.monitor_changed.emit())

    @staticmethod
    def _caption(text):
        l = QLabel(text); l.setObjectName("FooterCaption")
        return l

    def paintEvent(self, _):
        # plain black, same as the app background
        p = QPainter(self)
        p.fillRect(self.rect(), QColor("#09090b"))
        p.fillRect(0, 0, self.width(), 1, QColor("#16161a"))

    def refresh(self, use_saved: bool):
        """Reload device lists, keeping the current (or saved) choice by name."""
        keep = self.names() if not use_saved and self.in_combo.count() else None
        inputs, outputs = self._engine.get_devices()
        st = self._settings
        try:
            default_out = sd.query_devices(sd.default.device[1])["name"].lower()
        except Exception:
            default_out = ""

        def fill(combo, items, wanted, guess):
            combo.blockSignals(True)
            combo.clear()
            want_i = guess_i = None
            for i, (idx, name) in enumerate(items):
                combo.addItem(name, idx)
                combo.setItemData(i, name, Qt.ItemDataRole.ToolTipRole)
                if wanted and name == wanted:
                    want_i = i
                if guess_i is None and guess(name.lower()):
                    guess_i = i
            combo.setCurrentIndex(want_i if want_i is not None else (guess_i or 0))
            combo.blockSignals(False)

        src = keep or {"input_device": st.input_device, "output_device": st.output_device,
                       "monitor_device": st.monitor_device}
        fill(self.in_combo, inputs, src["input_device"], lambda n: "gk51" in n)
        fill(self.out_combo, outputs, src["output_device"], lambda n: "cable input" in n)
        fill(self.mon_combo, outputs, src["monitor_device"],
             lambda n: bool(default_out) and n.startswith(default_out[:20]))

    def names(self) -> dict:
        return {"input_device": self.in_combo.currentText(),
                "output_device": self.out_combo.currentText(),
                "monitor_device": self.mon_combo.currentText()}


# ── main window ──────────────────────────────────────────────────────────────

class MainWindow(QMainWindow):
    def __init__(self, font_family: str = "Poppins"):
        super().__init__()
        self.setWindowTitle("Voice Beat")
        ico = BRAND / "app_icon.png"
        if ico.exists():
            self.setWindowIcon(QIcon(str(ico)))
        self.setMinimumSize(1180, 720)
        self.resize(1360, 820)
        self.setStyleSheet(app_style(font_family))

        self._settings = st = Settings.load()
        set_language(st.language)
        self._engine = AudioEngine(st.hostapi)
        self._soundboard = SoundboardPlayer()
        self._soundboard.set_engine(self._engine)
        self._want_monitor = False

        # pages
        self._voice_tab = VoiceTab(st.voice)
        self._sb_tab = SoundboardTab(self._soundboard)
        self._settings_tab = SettingsTab(st, self._voice_tab.presets)
        self._stack = QStackedWidget()
        for page in (self._voice_tab, self._sb_tab, self._settings_tab):
            self._stack.addWidget(page)

        self._rail = _Rail()
        self._top = _TopBar()
        self._pill = _ControlPill()
        self._panel = SidePanel(st)
        self._footer = _Footer(self._engine, st)

        central = QWidget(); central.setObjectName("Central")
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        body = QHBoxLayout(); body.setContentsMargins(0, 0, 0, 0); body.setSpacing(0)
        body.addWidget(self._rail)
        body.addWidget(_Center(self._top, self._stack, self._pill), 1)
        pw = QVBoxLayout(); pw.setContentsMargins(4, 14, 14, 14)
        pw.addWidget(self._panel)
        body.addLayout(pw)
        root.addLayout(body, 1)
        root.addWidget(self._footer)

        self._wire()
        self._engine.set_sound_device(self._footer.out_combo.currentData())
        self._apply_settings_to_engine()
        self._show_voice(self._voice_tab.current)
        self._settings_tab.set_device_names(self._footer.in_combo.currentText(),
                                            self._footer.mon_combo.currentText())
        self._sync_ui()

        self._hotkey_handles = []
        self._bridge = _HotkeyBridge()
        self._bridge.fired.connect(self._on_hotkey)
        self._bind_global_hotkeys()

        self._timer = QTimer(self)
        self._timer.setInterval(40)
        self._timer.timeout.connect(self._tick)
        self._timer.start()

        if st.auto_start:
            QTimer.singleShot(400, self.power_on)

    # ── wiring

    def _wire(self):
        self._rail.page_changed.connect(self._goto)
        self._top.search.textChanged.connect(self._on_search)
        self._top.help_clicked.connect(self._help)
        self._voice_tab.help_requested.connect(self._help)
        self._voice_tab.voice_changed.connect(self._on_voice)

        self._pill.power_clicked.connect(self.toggle_power)
        self._pill.mic_clicked.connect(lambda: self.set_voice_enabled(not self._engine.voice_enabled))
        self._pill.ear_clicked.connect(lambda: self.set_monitor(not self._want_monitor))
        self._pill.mute_clicked.connect(lambda: self.set_muted(not self._engine.mic_muted))

        self._panel.volume_changed.connect(self._engine.set_volume)
        self._panel.eq_changed.connect(self._engine.set_eq)
        self._panel.soundboard_volume_changed.connect(self._engine.set_soundboard_volume)

        s = self._settings_tab
        s.input_gain_changed.connect(self._engine.set_input_gain)
        s.monitor_volume_changed.connect(self._engine.set_monitor_volume)
        s.gate_changed.connect(self._engine.set_gate)
        s.hostapi_changed.connect(self._on_hostapi)
        s.hotkeys_changed.connect(self._bind_global_hotkeys)

        self._footer.input_changed.connect(self._restart_if_running)
        self._footer.output_changed.connect(self._restart_if_running)
        self._footer.monitor_changed.connect(self._on_monitor_device)

    def _apply_settings_to_engine(self):
        st = self._settings
        self._on_voice(self._voice_tab.current)
        self._engine.set_volume(st.volume)
        self._engine.set_eq(st.bass, st.mid, st.treble)
        self._engine.set_gate(st.gate_enabled, st.gate_threshold_db)
        self._engine.set_soundboard_volume(st.soundboard_volume)
        self._engine.set_input_gain(st.input_gain)
        self._engine.set_monitor_volume(st.monitor_volume)

    def _goto(self, idx: int):
        self._stack.setCurrentIndex(idx)
        self._rail.select(idx)
        self._top.search.setEnabled(idx != 2)
        self._on_search(self._top.search.text())

    def _on_search(self, text: str):
        page = self._stack.currentWidget()
        if hasattr(page, "filter_text"):
            page.filter_text(text)

    def _help(self):
        QMessageBox.information(self, T("Voice Beat — Yardım"), help_text())

    # ── voice

    def _on_voice(self, key: str):
        self._engine.set_voice(build_voice(self._voice_tab.presets[key]))
        self._show_voice(key)

    def _show_voice(self, key: str):
        info = self._voice_tab.info(key)
        self._panel.show_voice(key, info, voice_icon_name(key, info))

    # ── engine control

    def toggle_power(self):
        if self._engine.is_running:
            self.power_off()
        else:
            self.power_on()

    def power_on(self) -> bool:
        f = self._footer
        result = self._engine.start(f.in_combo.currentData(), f.out_combo.currentData())
        if result is not True:
            self._sync_ui()
            QMessageBox.warning(self, T("Ses başlatılamadı"), T(
                "{err}\n\nCihaz seçimini kontrol et veya Ayarlar → Ses → Gelişmiş'ten MME'yi dene.", err=result))
            return False
        if self._want_monitor:
            self._start_monitor()
        self._sync_ui()
        return True

    def power_off(self):
        self._engine.stop()
        self._sync_ui()

    def _restart_if_running(self):
        self._engine.set_sound_device(self._footer.out_combo.currentData())
        self._settings_tab.set_device_names(self._footer.in_combo.currentText(),
                                            self._footer.mon_combo.currentText())
        if self._engine.is_running:
            self.power_on()

    def _on_monitor_device(self):
        self._settings_tab.set_device_names(self._footer.in_combo.currentText(),
                                            self._footer.mon_combo.currentText())
        if self._engine.is_monitoring:
            self._start_monitor()

    def _start_monitor(self):
        result = self._engine.start_monitor(self._footer.mon_combo.currentData())
        if result is not True:
            self._want_monitor = False
            QMessageBox.warning(self, T("Kulaklık başlatılamadı"), str(result))

    def set_voice_enabled(self, on: bool):
        self._engine.voice_enabled = on
        self._sync_ui()

    def set_monitor(self, on: bool):
        self._want_monitor = on
        if self._engine.is_running:
            if on:
                self._start_monitor()
            else:
                self._engine.stop_monitor()
        self._sync_ui()

    def set_muted(self, on: bool):
        self._engine.mic_muted = on
        self._sync_ui()

    def _on_hostapi(self, api: str):
        self._settings.hostapi = api
        running = self._engine.is_running
        self._engine.stop()
        self._engine.set_preferred_api(api)
        self._footer.refresh(use_saved=False)
        self._engine.set_sound_device(self._footer.out_combo.currentData())
        if running:
            self.power_on()
        self._sync_ui()

    def _sync_ui(self):
        e = self._engine
        running = e.is_running
        self._pill.set_state(running, e.voice_enabled, self._want_monitor, e.mic_muted)
        f = self._footer
        f.status.setProperty("on", running); repolish(f.status)
        if not running:
            f.status.setText(T("Kapalı"))
            f.status_sub.setText(T("Başlatmak için güç tuşuna bas"))
        else:
            f.status.setText(T("Susturuldu") if e.mic_muted else T("Canlı"))
            name = T(self._voice_tab.info()["label"])
            f.status_sub.setText(T("Efekt: {name}", name=name) if e.voice_enabled
                                 else T("Efekt kapalı — doğal sesin gidiyor"))

    def _tick(self):
        e = self._engine
        if e.voice_error:
            err, e.voice_error = e.voice_error, None
            self._footer.status_sub.setText(T("Efekt hata verdi, temiz sese geçildi"))
            print("voice error:", err)
        rms = e.input_level if e.is_running else 0.0
        self._footer.meter.set_level(max(0.0, min(1.0, (20 * math.log10(rms + 1e-9) + 60) / 60)))
        self._settings_tab.update_levels(rms, e.output_level if e.is_running else 0.0)

    # ── hotkeys

    def _unbind_global_hotkeys(self):
        try:
            import keyboard
            for h in self._hotkey_handles:
                try:
                    keyboard.remove_hotkey(h)
                except Exception:
                    pass
        except ImportError:
            pass
        self._hotkey_handles = []

    def _bind_global_hotkeys(self):
        self._unbind_global_hotkeys()
        try:
            import keyboard
        except ImportError:
            return
        st = self._settings
        binds = [(combo, action) for action, combo in st.hotkeys.items() if combo]
        binds += [(combo, f"voice:{key}") for key, combo in st.voice_hotkeys.items() if combo]
        for combo, action in binds:
            try:
                self._hotkey_handles.append(
                    keyboard.add_hotkey(combo, lambda a=action: self._bridge.fired.emit(a)))
            except Exception as exc:
                print(f"kısayol {combo!r} kaydedilemedi: {exc}")

    def _on_hotkey(self, action: str):
        e = self._engine
        if action.startswith("voice:"):
            self._voice_tab.select(action[6:])
            return
        handlers = {
            "toggle_power": self.toggle_power,
            "toggle_voice": lambda: self.set_voice_enabled(not e.voice_enabled),
            "voice_on": lambda: self.set_voice_enabled(True),
            "voice_off": lambda: self.set_voice_enabled(False),
            "toggle_hear_myself": lambda: self.set_monitor(not self._want_monitor),
            "hear_on": lambda: self.set_monitor(True),
            "hear_off": lambda: self.set_monitor(False),
            "toggle_mute": lambda: self.set_muted(not e.mic_muted),
            "stop_sounds": self._soundboard.stop,
            "random_voice": self._voice_tab.random_voice,
            "show_window": self._bring_to_front,
        }
        h = handlers.get(action)
        if h:
            h()

    def _bring_to_front(self):
        self.showNormal()
        self.raise_()
        self.activateWindow()

    # ── shutdown

    def closeEvent(self, event):
        st = self._settings
        st.voice = self._voice_tab.current
        for k, v in {**self._panel.values(), **self._settings_tab.values(), **self._footer.names()}.items():
            setattr(st, k, v)
        try:
            st.save()
        except OSError as exc:
            print("ayarlar kaydedilemedi:", exc)
        self._unbind_global_hotkeys()
        self._sb_tab.unbind_hotkeys()
        self._engine.stop()
        self._engine._close_sound_stream()
        event.accept()
