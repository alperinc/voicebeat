import json
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path

SETTINGS_PATH = Path(__file__).resolve().parent.parent / "voicemonk_settings.json"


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
    soundboard_volume: int = 85
    hostapi: str = "Windows WASAPI"  # "MME" if a device stays silent under WASAPI
    hotkeys: dict = field(default_factory=lambda: {
        "toggle_voice": "ctrl+alt+f9",
        "toggle_hear_myself": "ctrl+alt+f10",
        "toggle_mute": "ctrl+alt+f11",
        "stop_sounds": "ctrl+alt+f12",
    })

    @classmethod
    def load(cls) -> "Settings":
        try:
            raw = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return cls()
        known = {f.name for f in fields(cls)}
        s = cls(**{k: v for k, v in raw.items() if k in known})
        s.hotkeys = {**cls().hotkeys, **(s.hotkeys or {})}
        return s

    def save(self) -> None:
        tmp = SETTINGS_PATH.with_suffix(".tmp")
        tmp.write_text(json.dumps(asdict(self), indent=2, ensure_ascii=False), encoding="utf-8")
        tmp.replace(SETTINGS_PATH)
