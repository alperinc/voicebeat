import math

import sounddevice as sd
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QComboBox, QFrame, QStackedWidget, QMessageBox, QButtonGroup, QProgressBar,
)
from PyQt6.QtCore import Qt, QTimer, QObject, pyqtSignal

from audio.engine import AudioEngine
from audio.settings import Settings
from audio.soundboard import SoundboardPlayer
from .voice_tab import VoiceTab
from .soundboard_tab import SoundboardTab
from .style import APP_STYLE, repolish

HOTKEY_LABELS = {
    "toggle_voice": "Efekt aç/kapa",
    "toggle_hear_myself": "Kendimi duy",
    "toggle_mute": "Sustur",
    "stop_sounds": "Sesleri durdur",
}


class _HotkeyBridge(QObject):
    # keyboard-library callbacks run on its own thread; a signal hops them to the Qt thread
    fired = pyqtSignal(str)


def _caption(text: str, name: str = "DeviceCaption") -> QLabel:
    lbl = QLabel(text)
    lbl.setObjectName(name)
    return lbl


class _Sidebar(QFrame):
    def __init__(self, stack: QStackedWidget, hotkeys: dict, hostapi: str, parent=None):
        super().__init__(parent)
        self.setObjectName("Sidebar")
        self.setFixedWidth(220)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 20, 14, 16)
        lay.setSpacing(4)

        brand = QHBoxLayout()
        brand.setSpacing(10)
        logo = QLabel("V"); logo.setObjectName("BrandLogo")
        logo.setFixedSize(38, 38)
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        names = QVBoxLayout(); names.setSpacing(0)
        n1 = QLabel("Voicemonk"); n1.setObjectName("BrandName")
        n2 = QLabel("Voice Studio"); n2.setObjectName("BrandSub")
        names.addWidget(n1); names.addWidget(n2)
        brand.addWidget(logo); brand.addLayout(names); brand.addStretch()
        lay.addLayout(brand)
        lay.addSpacing(28)

        lay.addWidget(_caption("MENÜ", "NavCaption"))
        lay.addSpacing(6)
        self._group = QButtonGroup(self)
        for i, text in enumerate(("🎙   Ses Değiştirici", "🎵   Soundboard")):
            btn = QPushButton(text)
            btn.setObjectName("NavBtn")
            btn.setCheckable(True)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda _, idx=i: stack.setCurrentIndex(idx))
            self._group.addButton(btn, i)
            lay.addWidget(btn)
        self._group.button(0).setChecked(True)

        lay.addStretch()
        lay.addWidget(_caption("KISAYOLLAR", "NavCaption"))
        lay.addSpacing(6)
        for action, label in HOTKEY_LABELS.items():
            row = QHBoxLayout()
            row.setContentsMargins(12, 0, 4, 0)
            l = QLabel(label); l.setStyleSheet("color:#6b7280; font-size:11px;")
            k = QLabel(hotkeys.get(action, "").upper())
            k.setStyleSheet("color:#9ca3af; font-size:10px; font-weight:600;"
                            "background:#161a22; border-radius:4px; padding:1px 6px;")
            row.addWidget(l); row.addStretch(); row.addWidget(k)
            lay.addLayout(row)
        lay.addSpacing(14)
        ver = QLabel(f"v1.1  ·  {hostapi.replace('Windows ', '')}"); ver.setObjectName("Version")
        lay.addWidget(ver)


class _BottomBar(QFrame):
    def __init__(self, engine: AudioEngine, settings: Settings, parent=None):
        super().__init__(parent)
        self.setObjectName("BottomBar")
        self._engine = engine
        self._settings = settings
        self._active = False
        self._meter_val = 0.0
        self.setFixedHeight(92)
        self._build()

        self._timer = QTimer(self)
        self._timer.setInterval(40)
        self._timer.timeout.connect(self._tick)
        self._timer.start()

    def _toggle_btn(self, text: str, tip: str, checked: bool = False, name: str = "ToggleBtn"):
        b = QPushButton(text)
        b.setObjectName(name)
        b.setCheckable(True)
        b.setChecked(checked)
        b.setToolTip(tip)
        b.setCursor(Qt.CursorShape.PointingHandCursor)
        return b

    def _build(self):
        lay = QHBoxLayout(self)
        lay.setContentsMargins(22, 0, 22, 0)
        lay.setSpacing(12)

        self._pwr = QPushButton("")  # Segoe MDL2 power icon
        self._pwr.setObjectName("PowerBtn")
        self._pwr.setFixedSize(52, 52)
        self._pwr.setCursor(Qt.CursorShape.PointingHandCursor)
        self._pwr.setToolTip("Ses işlemeyi başlat / durdur")
        self._pwr.clicked.connect(self._toggle)

        status = QVBoxLayout()
        status.setSpacing(4)
        self._status = QLabel("Kapalı"); self._status.setObjectName("StatusTitle")
        self._status_sub = QLabel(); self._status_sub.setObjectName("StatusSub")
        self._meter = QProgressBar(); self._meter.setObjectName("Meter")
        self._meter.setRange(0, 100)
        self._meter.setTextVisible(False)
        self._meter.setFixedSize(170, 6)
        status.addStretch()
        status.addWidget(self._status)
        status.addWidget(self._status_sub)
        status.addWidget(self._meter)
        status.addStretch()

        self.fx_btn = self._toggle_btn("✨ Efekt", "Ses efektini aç / kapat (Ctrl+Alt+F9)", True)
        self.fx_btn.toggled.connect(self._on_fx)
        self.mon_btn = self._toggle_btn("🎧 Dinle", "Kendi sesini kulaklıktan dinle (Ctrl+Alt+F10)")
        self.mon_btn.clicked.connect(self._on_monitor)
        self.mute_btn = self._toggle_btn("🔇 Sustur", "Mikrofonu sustur (Ctrl+Alt+F11)", name="MuteBtn")
        self.mute_btn.toggled.connect(self._on_mute)

        self._in_combo, self._out_combo, self._mon_combo = QComboBox(), QComboBox(), QComboBox()
        for c in (self._in_combo, self._out_combo, self._mon_combo):
            c.setFixedWidth(180)
        self._refresh_devices(use_saved=True)

        refresh_btn = QPushButton("↻"); refresh_btn.setObjectName("IconBtn")
        refresh_btn.setFixedSize(34, 34)
        refresh_btn.setToolTip("Cihazları yenile")
        refresh_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        refresh_btn.clicked.connect(lambda: self._refresh_devices(use_saved=False))

        lay.addWidget(self._pwr)
        lay.addLayout(status)
        lay.addStretch()
        for b in (self.fx_btn, self.mon_btn, self.mute_btn):
            lay.addWidget(b)
        lay.addSpacing(6)
        for caption, combo in (("MİKROFON", self._in_combo), ("SANAL KABLO", self._out_combo),
                               ("KULAKLIK", self._mon_combo)):
            col = QVBoxLayout(); col.setSpacing(5)
            col.addStretch(); col.addWidget(_caption(caption)); col.addWidget(combo); col.addStretch()
            lay.addLayout(col)
        rc = QVBoxLayout(); rc.addStretch(); rc.addWidget(refresh_btn); rc.addSpacing(18)
        lay.addLayout(rc)
        self._update_status()

    # ── devices

    def _refresh_devices(self, use_saved: bool):
        inputs, outputs = self._engine.get_devices()
        st = self._settings
        try:
            default_out = sd.query_devices(sd.default.device[1])["name"].lower()
        except Exception:
            default_out = ""

        def fill(combo, items, saved, guess):
            combo.blockSignals(True)
            combo.clear()
            saved_i = guess_i = None
            for i, (idx, name) in enumerate(items):
                combo.addItem(name, idx)
                combo.setItemData(i, name, Qt.ItemDataRole.ToolTipRole)
                if use_saved and saved and name == saved:
                    saved_i = i
                if guess_i is None and guess(name.lower()):
                    guess_i = i
            pick = saved_i if saved_i is not None else guess_i
            combo.setCurrentIndex(pick or 0)
            combo.blockSignals(False)

        fill(self._in_combo, inputs, st.input_device, lambda n: "gk51" in n)
        fill(self._out_combo, outputs, st.output_device, lambda n: "cable input" in n)
        fill(self._mon_combo, outputs, st.monitor_device,
             lambda n: bool(default_out) and n.startswith(default_out[:20]))

    def device_names(self) -> dict:
        return {"input_device": self._in_combo.currentText(),
                "output_device": self._out_combo.currentText(),
                "monitor_device": self._mon_combo.currentText()}

    # ── actions

    def _toggle(self):
        if not self._active:
            result = self._engine.start(self._in_combo.currentData(), self._out_combo.currentData())
            if result is not True:
                QMessageBox.warning(self, "Ses başlatılamadı", str(result))
                return
            self._set_active(True)
        else:
            self._engine.stop()
            self.mon_btn.setChecked(False)
            self._set_active(False)

    def toggle_monitor(self):
        self.mon_btn.setChecked(not self.mon_btn.isChecked())
        self._on_monitor()

    def _on_monitor(self):
        if not self._active:
            self.mon_btn.setChecked(False)
            QMessageBox.information(self, "Bilgi", "Önce güç tuşuyla sesi başlat.")
            return
        if self.mon_btn.isChecked():
            result = self._engine.start_monitor(self._mon_combo.currentData())
            if result is not True:
                self.mon_btn.setChecked(False)
                QMessageBox.warning(self, "Monitör başlatılamadı", str(result))
        else:
            self._engine.stop_monitor()

    def _on_fx(self, on: bool):
        self._engine.voice_enabled = on
        self._update_status()

    def _on_mute(self, on: bool):
        self._engine.mic_muted = on
        self._update_status()

    def _set_active(self, on: bool):
        self._active = on
        for w in (self._pwr, self._status):
            w.setProperty("on", on)
            repolish(w)
        self._update_status()

    def _update_status(self):
        if not self._active:
            self._status.setText("Kapalı")
            self._status_sub.setText("Başlatmak için güç tuşuna bas")
            return
        self._status.setText("Susturuldu" if self.mute_btn.isChecked() else "Canlı")
        self._status_sub.setText("Efekt kapalı — doğal sesin gidiyor" if not self.fx_btn.isChecked()
                                 else "Sesin sanal kabloya gidiyor")

    def _tick(self):
        if self._engine.voice_error:
            err, self._engine.voice_error = self._engine.voice_error, None
            self._status_sub.setText("Efekt hata verdi, temiz sese geçildi")
            print("voice error:", err)
        rms = self._engine.input_level if self._active else 0.0
        db = 20 * math.log10(rms + 1e-9)
        target = max(0.0, min(100.0, (db + 60) / 60 * 100))
        self._meter_val = target if target > self._meter_val else self._meter_val * 0.85
        self._meter.setValue(int(self._meter_val))


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Voicemonk")
        self.setMinimumSize(1240, 720)
        self.resize(1300, 780)
        self.setStyleSheet(APP_STYLE)

        self._settings   = Settings.load()
        self._engine     = AudioEngine(self._settings.hostapi)
        self._soundboard = SoundboardPlayer()
        self._soundboard.set_engine(self._engine)

        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)

        self._stack     = QStackedWidget()
        self._voice_tab = VoiceTab(self._settings)
        self._sb_tab    = SoundboardTab(self._soundboard, self._settings.soundboard_volume)
        self._stack.addWidget(self._voice_tab)
        self._stack.addWidget(self._sb_tab)
        body.addWidget(_Sidebar(self._stack, self._settings.hotkeys, self._settings.hostapi))
        body.addWidget(self._stack, 1)
        root.addLayout(body, 1)
        self._bottom = _BottomBar(self._engine, self._settings)
        root.addWidget(self._bottom)

        self._apply_settings_to_engine()
        self._voice_tab.voice_changed.connect(self._on_voice)
        self._voice_tab.volume_changed.connect(self._engine.set_volume)
        self._voice_tab.eq_changed.connect(self._engine.set_eq)
        self._voice_tab.gate_changed.connect(self._engine.set_gate)
        self._sb_tab.volume_changed.connect(self._engine.set_soundboard_volume)

        self._hotkey_handles = []
        self._bridge = _HotkeyBridge()
        self._bridge.fired.connect(self._on_hotkey)
        self._bind_global_hotkeys()

    def _apply_settings_to_engine(self):
        st = self._settings
        self._on_voice(self._voice_tab.current)
        self._engine.set_volume(st.volume)
        self._engine.set_eq(st.bass, st.mid, st.treble)
        self._engine.set_gate(st.gate_enabled, st.gate_threshold_db)
        self._engine.set_soundboard_volume(st.soundboard_volume)

    def _on_voice(self, key: str):
        self._engine.set_voice(self._voice_tab.presets[key]["spec"])

    def _bind_global_hotkeys(self):
        try:
            import keyboard
        except ImportError:
            return
        for action, combo in self._settings.hotkeys.items():
            if not combo:
                continue
            try:
                self._hotkey_handles.append(
                    keyboard.add_hotkey(combo, lambda a=action: self._bridge.fired.emit(a)))
            except Exception as exc:
                print(f"hotkey {combo!r} kaydedilemedi: {exc}")

    def _on_hotkey(self, action: str):
        b = self._bottom
        if action == "toggle_voice":
            b.fx_btn.toggle()
        elif action == "toggle_mute":
            b.mute_btn.toggle()
        elif action == "toggle_hear_myself":
            b.toggle_monitor()
        elif action == "stop_sounds":
            self._soundboard.stop()

    def closeEvent(self, event):
        st = self._settings
        st.voice = self._voice_tab.current
        for k, v in {**self._voice_tab.values(), **self._bottom.device_names()}.items():
            setattr(st, k, v)
        st.soundboard_volume = self._sb_tab.volume_slider.value()
        try:
            st.save()
        except OSError as exc:
            print("ayarlar kaydedilemedi:", exc)
        try:
            import keyboard
            for h in self._hotkey_handles:
                keyboard.remove_hotkey(h)
        except Exception:
            pass
        self._engine.stop()
        event.accept()
