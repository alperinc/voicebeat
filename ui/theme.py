"""Light / dark palettes. Everything (QSS and custom painted widgets) reads colours from here.

The theme is picked once at startup (Settings.theme); switching restarts the app.
"""
from PyQt6.QtGui import QColor

ACCENT = "#ff6a00"

DARK = {
    "bg": "#09090b", "rail": "#09090b", "rail_border": "#141418", "rail_hover": "#18181c",
    "surface": "#111114", "surface2": "#18181c", "surface3": "#202026", "border": "#232329", "border2": "#2c2c33",
    "text": "#f4f4f5", "text2": "#e4e4e7", "text3": "#c9c9d1", "muted": "#8b8b94", "hint": "#6b6b74",
    "icon": "#a1a1aa", "icon_strong": "#d4d4d8", "on_accent": "#ffffff",
    "input": "#141417", "input_border": "#1f1f25", "tooltip": "#1c1c21",
    "track": "#1b1b20", "valbox": "#121216", "valbox_border": "#2a2a31",
    "switch_off": "#2e2e35", "knob_off": "#9a9aa3", "dot_off": "#2a2a31",
    "disc0": "#3b3b42", "disc1": "#232328", "disc2": "#18181c", "ink": (255, 255, 255), "badge_rim": "#0d0d10",
    "pill_bg": (26, 26, 31, 245), "pill_border": "#2e2e36", "pill_btn": "#26262c", "pill_btn_hover": "#303037",
    "mic_off0": "#3a3a42", "mic_off1": "#1c1c21", "mic_off_border": "#3a3a42", "mic_off_icon": "#ffffff",
    "add_bg": "#18181c", "add_bg_hover": "#1e1e24", "add_border": "#3a3a42", "key_chip": "#2a2a31",
    "footer_bg": "#09090b", "footer_line": "#16161a",
    "banner_voices": ("#1d0c02", "#120a06", "#0d0d10"), "banner_panel": ("#2a1205", "#100c0a"),
    "banner_title": "#ffffff", "banner_sub": "rgba(255,255,255,190)",
    "primary_bg": ACCENT, "primary_hover": "#ff7f22", "primary_text": "#ffffff", "primary_border": ACCENT,
    "dark_btn_bg": "rgba(20,20,24,220)", "dark_btn_hover": "rgba(40,40,46,230)", "dark_btn_border": "rgba(255,255,255,30)",
    "dark_btn_text": "#ffffff", "scroll": "#2a2a31", "scroll_hover": "#3a3a42",
}

LIGHT = {
    "bg": "#ffffff", "rail": "#f7f5f2", "rail_border": "#ebe6df", "rail_hover": "#efebe5",
    "surface": "#faf8f5", "surface2": "#f2efea", "surface3": "#e9e5df", "border": "#ebe6df", "border2": "#ddd7cf",
    "text": "#1c1c21", "text2": "#2b2b31", "text3": "#3f3f46", "muted": "#6b6b74", "hint": "#8f8f98",
    "icon": "#71717a", "icon_strong": "#3f3f46", "on_accent": "#ffffff",
    "input": "#ffffff", "input_border": "#e3ded7", "tooltip": "#ffffff",
    "track": "#f1eee9", "valbox": "#ffffff", "valbox_border": "#e2ddd6",
    "switch_off": "#dcd7d0", "knob_off": "#ffffff", "dot_off": "#e2ddd6",
    "disc0": "#fbfaf8", "disc1": "#ece8e3", "disc2": "#ddd8d1", "ink": (0, 0, 0), "badge_rim": "#faf8f5",
    "pill_bg": (255, 255, 255, 250), "pill_border": "#e5e0d8", "pill_btn": "#f2efea", "pill_btn_hover": "#e9e5df",
    "mic_off0": "#f4f2ee", "mic_off1": "#dcd7cf", "mic_off_border": "#d6d0c7", "mic_off_icon": "#52525b",
    "add_bg": "#faf8f5", "add_bg_hover": "#fff4ec", "add_border": "#d6d0c7", "key_chip": "#efebe5",
    "footer_bg": "#faf8f5", "footer_line": "#ebe6df",
    "banner_voices": ("#fff1e6", "#ffe2cc", "#fff8f2"), "banner_panel": ("#ffe8d8", "#fff7f0"),
    "banner_title": "#1c1c21", "banner_sub": "rgba(28,28,33,175)",
    "primary_bg": "#fff1e7", "primary_hover": "#ffe4d1", "primary_text": "#e45a00", "primary_border": "#ffb98a",
    "dark_btn_bg": "rgba(255,255,255,235)", "dark_btn_hover": "#ffffff", "dark_btn_border": "#e3ded7",
    "dark_btn_text": "#1c1c21", "scroll": "#ddd7cf", "scroll_hover": "#cfc8bf",
}

THEMES = {"light": LIGHT, "dark": DARK}
_name = "light"
P = LIGHT


def set_theme(name: str):
    global _name, P
    _name = name if name in THEMES else "light"
    P = THEMES[_name]


def name() -> str:
    return _name


def is_light() -> bool:
    return _name == "light"


def c(key: str) -> str:
    return P[key]


def qc(key: str, alpha: int | None = None) -> QColor:
    v = P[key]
    col = QColor(*v) if isinstance(v, tuple) else QColor(v)
    if alpha is not None:
        col.setAlpha(alpha)
    return col


def ink(alpha: int) -> QColor:
    """Foreground tint: white on dark, black on light."""
    return QColor(*P["ink"], alpha)
