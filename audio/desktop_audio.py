"""Desktop audio capture: records what the PC plays (WASAPI loopback) so it can be sent to the virtual mic."""
import threading
import warnings

import numpy as np

try:
    import comtypes  # noqa: F401 - must come first: soundcard switches this thread's COM mode and comtypes then fails
except Exception:
    pass
try:
    import soundcard as _sc
except Exception:  # pragma: no cover - optional dependency
    _sc = None

SR = 48000
CHUNK = 480  # 10 ms


def available() -> bool:
    return _sc is not None


def output_devices() -> list[str]:
    """Playback devices that can be captured. Virtual cables are left out: capturing one would feed back."""
    if _sc is None:
        return []
    try:
        return [s.name for s in _sc.all_speakers() if "cable" not in s.name.lower()]
    except Exception:
        return []


def default_device() -> str:
    try:
        return _sc.default_speaker().name if _sc else ""
    except Exception:
        return ""


class DesktopCapture:
    """Background loopback recorder that pushes mono float blocks into `sink(block)`."""

    def __init__(self, sink):
        self._sink = sink
        self._thread = None
        self._stop = threading.Event()
        self.device = ""        # "" = follow the Windows default output
        self.error: str | None = None
        self.running = False

    def start(self, device: str = ""):
        self.stop()
        if _sc is None:
            self.error = "soundcard package missing"
            return False
        self.device = device or ""
        self._stop.clear()
        self.error = None
        self._thread = threading.Thread(target=self._run, name="desktop-audio", daemon=True)
        self._thread.start()
        self.running = True
        return True

    def stop(self):
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=1.0)
        self._thread = None
        self.running = False

    def _run(self):
        warnings.simplefilter("ignore")  # soundcard warns on every discontinuity
        import ctypes
        com = ctypes.windll.ole32.CoInitializeEx(None, 0) in (0, 1)  # this thread joins the MTA
        try:
            name = self.device or _sc.default_speaker().name
            if "cable" in name.lower():
                raise RuntimeError("virtual cable can't be captured (feedback loop)")
            mic = _sc.get_microphone(id=name, include_loopback=True)
            with mic.recorder(samplerate=SR, channels=2, blocksize=CHUNK) as rec:
                while not self._stop.is_set():
                    data = rec.record(numframes=CHUNK)
                    if data.size:
                        self._sink(data.mean(axis=1).astype(np.float64))
        except Exception as exc:
            self.error = f"{type(exc).__name__}: {exc}"
        finally:
            self.running = False
            if com:
                ctypes.windll.ole32.CoUninitialize()
