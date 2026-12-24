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
    "pill_icon": "#d4d4d8",
    "pill_bg": (26, 26, 31, 245), "pill_border": "#2e2e36", "pill_btn": "#26262c", "pill_btn_hover": "#303037",
    "mic_off0": "#3a3a42", "mic_off1": "#1c1c21", "mic_off_border": "#3a3a42", "mic_off_icon": "#ffffff",
    "add_bg": "#18181c", "add_bg_hover": "#1e1e24", "add_border": "#3a3a42", "key_chip": "#2a2a31",
    "footer_bg": "#09090b", "footer_line": "#16161a",
    "footer_text": "#f4f4f5", "footer_muted": "#8b8b94", "footer_hint": "#6b6b74",
    "footer_input": "#141417", "footer_input_border": "#1f1f25", "footer_input_text": "#e4e4e7",
    "footer_icon": "#d4d4d8", "footer_dot_off": "#2a2a31",
    "footer_on": "#ff8a3d", "primary_pressed": "#e65f00",
    "banner_voices": ("#1d0c02", "#120a06", "#0d0d10"), "banner_panel": ("#2a1205", "#100c0a"),
    "banner_title": "#ffffff", "banner_sub": "rgba(255,255,255,190)",
    "primary_bg": ACCENT, "primary_hover": "#ff7f22", "primary_text": "#ffffff", "primary_border": ACCENT,
    "dark_btn_bg": "rgba(20,20,24,220)", "dark_btn_hover": "rgba(40,40,46,230)", "dark_btn_border": "rgba(255,255,255,30)",
    "dark_btn_text": "#ffffff", "scroll": "#2a2a31", "scroll_hover": "#3a3a42",
    "rail_icon": "#a1a1aa", "rail_hint": "#6b6b74",
}

# Signature ("launch colour", the default): neutral white surfaces, navy ink and a navy rail +
# footer frame (the device colour #01143F) with a wave pattern, dark banners, orange for
# everything active. Matches the MiniDisc / headphone / fader artwork.
NAVY = "#0b1f52"
SIGNATURE = {
    "bg": "#f6f6f7", "rail": "#08173f", "rail_border": "#08173f", "rail_hover": "#1a3374",
    "rail_top": "#14307a", "rail_mid": "#0d2259",
    "rail_icon": "#9fb0d6", "rail_hint": "#5f74a6",
    "surface": "#ffffff", "surface2": "#f1f1f3", "surface3": "#e7e7eb", "border": "#e7e7eb", "border2": "#d9d9df",
    "text": "#0d1b3e", "text2": "#1b2a52", "text3": "#33436d", "muted": "#5b6a8e", "hint": "#8995b3",
    "icon": "#66749a", "icon_strong": "#1f2f5c", "on_accent": "#ffffff",
    "input": "#ffffff", "input_border": "#dcdce2", "tooltip": "#ffffff",
    "track": "#f1f1f3", "valbox": "#ffffff", "valbox_border": "#dcdce2",
    "switch_off": "#d4d4db", "knob_off": "#ffffff", "dot_off": "#dcdce2",
    "disc0": "#ffffff", "disc1": "#ececef", "disc2": "#d8d8de", "ink": (13, 27, 62), "badge_rim": "#ffffff",
    # control pill: navy bar; mic is an ice-white disc when off, orange with glow when on
    "pill_bg": (8, 23, 63, 245), "pill_border": "#1c3373", "pill_btn": "#122a68", "pill_btn_hover": "#1b377c",
    "pill_icon": "#dbe3f6", "pill_btn_on": "rgba(255,106,0,60)",
    "mic_off0": "#ffffff", "mic_off1": "#dfe6f5", "mic_off_border": "#2f4f9e", "mic_off_icon": "#0b1f52",
    "add_bg": "#ffffff", "add_bg_hover": "#fff4ec", "add_border": "#cfcfd6", "key_chip": "#ececef",
    "footer_bg": "#08173f", "footer_line": "#08173f",   # deep navy: the rail fades into it seamlessly
    "footer_text": "#ffffff", "footer_muted": "#9fb0d6", "footer_hint": "#7086b8",
    "footer_input": "#0f2257", "footer_input_border": "#1c3373", "footer_input_text": "#eef2fb",
    "footer_icon": "#c9d4ee", "footer_dot_off": "#1c3070",
    "footer_on": "#ff8a3d", "primary_pressed": "#e65f00",
    "banner_voices": ("#f5f7ff", "#e6edff", "#bdcff8"), "banner_panel": ("#f5f7ff", "#bdcff8"),
    "banner_title": "#ffffff", "banner_sub": "rgba(255,255,255,190)",   # banners are dark in both themes
    "primary_bg": ACCENT, "primary_hover": "#ff7f22", "primary_text": "#ffffff", "primary_border": ACCENT,
    "dark_btn_bg": "#ffffff", "dark_btn_hover": "#f6f6f7", "dark_btn_border": "#d9d9df",
    "dark_btn_text": "#0d1b3e", "scroll": "#d9d9df", "scroll_hover": "#c2c2ca",
}

# Light: the original warm peach / cream theme with light banners.
LIGHT = {
    "bg": "#ffffff", "rail": "#f7f5f2", "rail_border": "#ebe6df", "rail_hover": "#efebe5",
    "rail_icon": "#71717a", "rail_hint": "#8f8f98",
    "surface": "#faf8f5", "surface2": "#f2efea", "surface3": "#e9e5df", "border": "#ebe6df", "border2": "#ddd7cf",
    "text": "#1c1c21", "text2": "#2b2b31", "text3": "#3f3f46", "muted": "#6b6b74", "hint": "#8f8f98",
    "icon": "#71717a", "icon_strong": "#3f3f46", "on_accent": "#ffffff",
    "input": "#ffffff", "input_border": "#e3ded7", "tooltip": "#ffffff",
    "track": "#f1eee9", "valbox": "#ffffff", "valbox_border": "#e2ddd6",
    "switch_off": "#dcd7d0", "knob_off": "#ffffff", "dot_off": "#e2ddd6",
    "disc0": "#fbfaf8", "disc1": "#ece8e3", "disc2": "#ddd8d1", "ink": (0, 0, 0), "badge_rim": "#faf8f5",
    "pill_icon": "#3f3f46",
    "pill_bg": (255, 255, 255, 250), "pill_border": "#e5e0d8", "pill_btn": "#f2efea", "pill_btn_hover": "#e9e5df",
    "mic_off0": "#f4f2ee", "mic_off1": "#dcd7cf", "mic_off_border": "#d6d0c7", "mic_off_icon": "#52525b",
    "add_bg": "#faf8f5", "add_bg_hover": "#fff4ec", "add_border": "#d6d0c7", "key_chip": "#efebe5",
    "footer_bg": "#faf8f5", "footer_line": "#ebe6df",
    "footer_text": "#6b6b74", "footer_muted": "#8f8f98", "footer_hint": "#8f8f98",
    "footer_input": "#ffffff", "footer_input_border": "#e3ded7", "footer_input_text": "#2b2b31",
    "footer_icon": "#3f3f46", "footer_dot_off": "#e2ddd6", "footer_on": "#e45a00", "primary_pressed": "#ffd9bf",
    "banner_voices": ("#fff1e6", "#ffe2cc", "#fff8f2"), "banner_panel": ("#ffe8d8", "#fff7f0"),
    "banner_title": "#1c1c21", "banner_sub": "rgba(28,28,33,175)",
    "primary_bg": "#fff1e7", "primary_hover": "#ffe4d1", "primary_text": "#e45a00", "primary_border": "#ffb98a",
    "dark_btn_bg": "rgba(255,255,255,235)", "dark_btn_hover": "#ffffff", "dark_btn_border": "#e3ded7",
    "dark_btn_text": "#1c1c21", "scroll": "#ddd7cf", "scroll_hover": "#cfc8bf",
}

THEMES = {"signature": SIGNATURE, "light": LIGHT, "dark": DARK}
ORDER = ("signature", "light", "dark")
DEFAULT = "signature"


def next_theme(name: str) -> str:
    return ORDER[(ORDER.index(name) + 1) % len(ORDER)] if name in ORDER else DEFAULT
_name = DEFAULT
P = SIGNATURE


def set_theme(name: str):
    global _name, P
    _name = name if name in THEMES else DEFAULT
    P = THEMES[_name]


def name() -> str:
    return _name


def is_light() -> bool:
    """True for the light-surfaced themes (signature and light)."""
    return _name != "dark"


def is_signature() -> bool:
    return _name == "signature"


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
