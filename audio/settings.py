import json
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path

from .paths import ROOT
SETTINGS_PATH = ROOT / "voicebeat_settings.json"
LEGACY_PATH = ROOT / "voicemonk_settings.json"

DEFAULT_HOTKEYS = {
    "toggle_power": "",
    "toggle_voice": "ctrl+alt+f9",
    "voice_on": "",
    "voice_off": "",
    "toggle_hear_myself": "ctrl+alt+f10",
    "hear_on": "",
    "hear_off": "",
    "toggle_mute": "ctrl+alt+f11",
    "stop_sounds": "ctrl+alt+f12",
    "toggle_desktop_audio": "",
    "random_voice": "",
    "toggle_record": "num *",
    "show_window": "",
}


@dataclass
class Settings:
    input_device: str = ""
    output_device: str = ""
    monitor_device: str = ""
    voice: str = "clean"
    volume: int = 79
    bass: int = 50
    mid: int = 42
    treble: int = 50
    gate_enabled: bool = True
    gate_threshold_db: int = -50
    auto_level: bool = True
    noise_suppression: bool = True
    soundboard_volume: int = 85
    soundboard_local_volume: int = 25
    input_gain: int = 100
    monitor_volume: int = 100
    desktop_audio: bool = False
    desktop_volume: int = 60
    desktop_device: str = ""   # "" = Windows default output
    record_mode: str = "all"   # all | mic | others (everything except your mic)
    language: str = "en"
    theme: str = "signature"
    hostapi: str = "Windows WASAPI"  # "MME" if a device stays silent under WASAPI
    start_minimized: bool = False
    auto_start: bool = False
    previous_default_mic: str = ""  # Windows device id to restore when "default mic" is turned off
    hotkeys: dict = field(default_factory=lambda: dict(DEFAULT_HOTKEYS))
    voice_hotkeys: dict = field(default_factory=dict)  # voice key -> combo

    @classmethod
    def load(cls) -> "Settings":
        raw = None
        for path in (SETTINGS_PATH, LEGACY_PATH):
            try:
                raw = json.loads(path.read_text(encoding="utf-8"))
                break
            except (OSError, ValueError):
                continue
        if raw is None:
            return cls()
        known = {f.name for f in fields(cls)}
        s = cls(**{k: v for k, v in raw.items() if k in known})
        s.hotkeys = {**DEFAULT_HOTKEYS, **(s.hotkeys or {})}
        s.voice_hotkeys = dict(s.voice_hotkeys or {})
        return s

    def save(self) -> None:
        tmp = SETTINGS_PATH.with_suffix(".tmp")
        tmp.write_text(json.dumps(asdict(self), indent=2, ensure_ascii=False), encoding="utf-8")
        tmp.replace(SETTINGS_PATH)
