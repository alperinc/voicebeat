"""Global shortcuts.

The keyboard library matches keys by name or scan code, and both are ambiguous: "6" is the key above
the letters and numpad 6, and numpad 6 shares its scan code with the right arrow. Here every binding
also says whether it means the numpad key, so one key never triggers another one's shortcut.

Combos look like "ctrl+alt+f9"; numpad keys are written "num 6", "num *", "num enter".
"""
import ctypes
import time
from typing import Callable, NamedTuple

NUMPAD = {"0": 82, "1": 79, "2": 80, "3": 81, "4": 75, "5": 76, "6": 77, "7": 71, "8": 72, "9": 73,
          ".": 83, "+": 78, "-": 74, "*": 55, "/": 53, "enter": 28}
_NUMPAD_NAMES = {code: f"num {name}" for name, code in NUMPAD.items()}
_OLD_NAMES = {"plus": "+", "minus": "-", "decimal": ".", ",": ".", "comma": "."}
_MODS = ("ctrl", "alt", "shift", "windows", "alt gr")
REPEAT = 1.1     # a held key repeats faster than this; a longer gap means its release was missed


class Spec(NamedTuple):
    mods: frozenset
    codes: frozenset
    numpad: bool


class Binding(NamedTuple):
    id: str
    label: str
    combo: str
    callback: Callable[[], None]


def to_numpad(key: str | None) -> str | None:
    """Sound keys are numpad keys only. Older versions saved "6" or "plus"; anything else is dropped."""
    k = (key or "").strip().lower()
    k = k[4:] if k.startswith("num ") else k
    k = _OLD_NAMES.get(k, k)
    return f"num {k}" if k in NUMPAD else None


def parse(combo: str) -> Spec | None:
    """None if it isn't modifiers plus exactly one key."""
    import keyboard
    combo = combo.strip().lower()
    mods = set()
    while True:                      # split by hand: "num +" ends with the separator
        head, sep, rest = combo.partition("+")
        if not sep or not rest or head.strip() not in _MODS:
            break
        mods.add(head.strip())
        combo = rest.strip()
    if combo.startswith("num ") and combo[4:] in NUMPAD:
        return Spec(frozenset(mods), frozenset({NUMPAD[combo[4:]]}), True)
    keys = []
    for k in ([combo] if len(combo) == 1 else combo.split("+")):
        k = k.strip()
        mods.add(k) if k in _MODS else keys.append(k)
    if len(keys) != 1:
        return None
    try:
        codes = set(keyboard.key_to_scan_codes(keys[0]))
    except ValueError:
        return None
    # the library lists numpad 6 under "6" too; its code without the numpad flag is the right arrow
    twin = NUMPAD.get(_OLD_NAMES.get(keys[0], keys[0]))
    return Spec(frozenset(mods), frozenset(codes - {twin} or codes), False)


def _held_mods() -> frozenset:
    """Modifiers held right now, asked from Windows so a missed key release can't leave one stuck."""
    down = lambda vk: bool(ctypes.windll.user32.GetAsyncKeyState(vk) & 0x8000)
    if down(0xA5) and down(0xA2):    # AltGr arrives as left ctrl + right alt
        mods = {"alt gr"}
    else:
        mods = {name for name, vk in (("ctrl", 0x11), ("alt", 0x12)) if down(vk)}
    if down(0x10):
        mods.add("shift")
    if down(0x5B) or down(0x5C):
        mods.add("windows")
    return frozenset(mods)


class Hotkeys:
    """One keyboard hook for the whole app. Callbacks run on the keyboard library's thread."""

    def __init__(self):
        self._groups: dict[str, list[Binding]] = {}
        self._active: list[tuple[Spec, Binding]] = []
        self._extra: list = []       # several plain keys at once ("a+b"): left to the library
        self._down: dict = {}
        self._capture = None
        self._unhook = None

    def bind(self, group: str, bindings: list[Binding]):
        """Replace all shortcuts of one group."""
        self._groups[group] = bindings
        self._rebuild()

    def capture(self, callback: Callable[[str, bool], None] | None):
        """While set, key presses go to callback(combo, is_numpad) and trigger no shortcut."""
        self._start()
        self._capture = callback

    def owner(self, combo: str, exclude_id: str) -> str | None:
        """Label of the other shortcut that already uses this combo."""
        want = parse(combo)
        for b in (b for group in self._groups.values() for b in group):
            if b.id != exclude_id and (b.combo == combo or (want and parse(b.combo) == want)):
                return b.label
        return None

    def stop(self):
        self._groups.clear()
        self._rebuild()
        if self._unhook:
            self._unhook()
            self._unhook = None

    def _start(self):
        if self._unhook is None:
            import keyboard
            self._unhook = keyboard.hook(self._on_event)

    def _rebuild(self):
        import keyboard
        for remove in self._extra:
            try:
                remove()
            except (KeyError, ValueError):
                pass
        self._extra = []
        active = []
        for b in (b for group in self._groups.values() for b in group):
            spec = parse(b.combo)
            if spec:
                active.append((spec, b))
                continue
            try:
                self._extra.append(keyboard.add_hotkey(b.combo, b.callback))
            except Exception as exc:
                print(f"kısayol {b.combo!r} kaydedilemedi: {exc}")
        self._active = active
        if active:
            self._start()

    def _on_event(self, e):
        import keyboard
        code = e.scan_code
        numpad = bool(e.is_keypad) and code in _NUMPAD_NAMES
        key = (code, numpad)
        if e.event_type == "up":
            self._down.pop(key, None)
            return
        now = time.monotonic()
        last = self._down.get(key)
        self._down[key] = now
        if last is not None and now - last < REPEAT:
            return                                   # held down: only the first press counts
        if keyboard.is_modifier(code):
            return
        mods = _held_mods()
        if self._capture:
            name = _NUMPAD_NAMES[code] if numpad else (e.name or "").replace("+", "plus")
            if name and name != "unknown":
                self._capture("+".join([m for m in _MODS if m in mods] + [name]), numpad)
            return
        hits = [(s, b) for s, b in self._active if s.numpad == numpad and code in s.codes]
        # a plain numpad key also works while a game has ctrl or shift held, unless that exact combo is taken
        run = [b for s, b in hits if s.mods == mods] or [b for s, b in hits if numpad and not s.mods]
        for b in run:
            b.callback()


hub = Hotkeys()
