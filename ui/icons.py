"""Brand assets, bundled fonts and Font Awesome icons (via qtawesome)."""
from pathlib import Path

from PyQt6.QtGui import QFontDatabase, QIcon, QPixmap

from audio.paths import ROOT

ASSETS  = ROOT / "assets"
BRAND   = ASSETS / "brand"
BANNERS = ASSETS / "banners"   # drop voices.png / soundboard.png / panel.png here to replace placeholders

ACCENT       = "#ff6a00"
ACCENT_LIGHT = "#ff8a3d"
TEXT         = "#f4f4f5"
MUTED        = "#8b8b94"

try:
    import qtawesome as _qta
except ImportError:  # app still runs, just without vector icons
    _qta = None


def load_fonts() -> str:
    families = set()
    for f in sorted((ASSETS / "fonts").glob("*.ttf")):
        fid = QFontDatabase.addApplicationFont(str(f))
        if fid >= 0:
            families.update(QFontDatabase.applicationFontFamilies(fid))
    return "Poppins" if "Poppins" in families else "Segoe UI"


def icon(name: str, color: str = "#d4d4d8", on: str | None = None) -> QIcon:
    if _qta is None:
        return QIcon()
    opts = {"color": color, "color_active": color}
    if on:
        opts.update(color_on=on, color_on_active=on)
    try:
        return _qta.icon(name, **opts)
    except Exception:
        try:
            return _qta.icon("fa6s.wand-magic-sparkles", color=color)
        except Exception:
            return QIcon()


def pixmap(name: str, size: int, color: str = "#ffffff") -> QPixmap:
    ic = icon(name, color)
    return ic.pixmap(size, size) if not ic.isNull() else QPixmap()


def brand(name: str) -> QPixmap:
    return QPixmap(str(BRAND / name))


def asset_image(folder: str, name: str) -> QPixmap | None:
    """assets/<folder>/<name>.png|jpg|webp if the user dropped one in, else None."""
    for ext in (".png", ".jpg", ".jpeg", ".webp"):
        p = ASSETS / folder / f"{name}{ext}"
        if p.exists():
            pm = QPixmap(str(p))
            if not pm.isNull():
                return pm
    return None


def banner(name: str) -> QPixmap | None:
    for ext in (".png", ".jpg", ".jpeg", ".webp"):
        p = BANNERS / f"{name}{ext}"
        if p.exists():
            pm = QPixmap(str(p))
            if not pm.isNull():
                return pm
    return None


VOICE_ICONS = {
    "clean": "fa6s.microphone",
    "deep": "fa6s.arrow-trend-down",
    "giant": "fa6s.chess-rook",
    "chipmunk": "fa6s.otter",
    "baby": "fa6s.baby",
    "male-to-female": "fa6s.person-dress",
    "female-to-male": "fa6s.person",
    "robot": "fa6s.robot",
    "dalek": "fa6s.satellite-dish",
    "demon": "fa6s.skull",
    "alien": "fa6s.user-astronaut",
    "ghost": "fa6s.ghost",
    "radio": "fa6s.radio",
    "telephone": "fa6s.phone",
    "megaphone": "fa6s.bullhorn",
    "cave": "fa6s.mountain",
    "stadium": "fa6s.people-group",
    "autotune": "fa6s.music",
    "drunk": "fa6s.beer-mug-empty",
    "whisper": "fa6s.wind",
}


def voice_icon_name(key: str, info: dict) -> str:
    return info.get("fa") or VOICE_ICONS.get(key, "fa6s.wand-magic-sparkles")
