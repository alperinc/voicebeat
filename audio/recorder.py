"""Audio recorder: mixes the live sources onto one timeline and streams it to an MP3 file.

Modes
  all     your voice + soundboard + everything the PC plays (friends on Discord, game, music)
  mic     only your voice, as the others hear it (effect included)
  others  everything except your mic
"""
import threading
import time
from datetime import datetime
from pathlib import Path

import numpy as np
import soundfile as sf

from .desktop_audio import DesktopCapture
from .process_loopback import ProcessLoopback

SR = 48000
MODES = ("all", "mic", "others")
LAG = SR // 2          # write half a second behind real time so every source has delivered
GAP = SR // 5          # a source this far off the clock was paused or drifted: realign it
CAP = SR * 4


def _limit(x: np.ndarray) -> np.ndarray:
    """Untouched up to 0.8, then rounds off smoothly towards 1.0 (several loud sources at once)."""
    a = np.abs(x)
    return np.where(a <= 0.8, x, np.sign(x) * (0.8 + 0.2 * np.tanh((a - 0.8) / 0.2)))


class Recorder:
    def __init__(self):
        self._lock = threading.Lock()
        self._buf = np.zeros((CAP, 2), np.float32)
        self._pos: dict[str, int] = {}
        self._read = 0
        self._t0 = 0.0
        self._file = None
        self._thread = None
        self._stop = threading.Event()
        self._pc = None
        self._direct_sounds = True
        self.active = False
        self.mode = "all"
        self.path: Path | None = None
        self.error: str | None = None      # recording had to stop (disk full...)

    # ── control

    def start(self, mode: str, folder: Path) -> bool:
        if self.active:
            return True
        self.mode = mode if mode in MODES else "all"
        self.error = None
        self._pos, self._read = {}, 0
        self._buf[:] = 0
        self._stop.clear()
        try:
            folder.mkdir(parents=True, exist_ok=True)
            stem = f"VoiceBeat_{datetime.now():%Y-%m-%d_%H-%M-%S}_{self.mode}"
            self.path = folder / f"{stem}.mp3"
            k = 2
            while self.path.exists():
                self.path = folder / f"{stem}_{k}.mp3"
                k += 1
            self._file = sf.SoundFile(str(self.path), "w", SR, 2, format="MP3", subtype="MPEG_LAYER_III",
                                      compression_level=0.2, bitrate_mode="VARIABLE")
        except Exception as exc:
            self.error = f"{type(exc).__name__}: {exc}"
            self._file = None
            return False
        self._t0 = time.perf_counter()
        self.active = True
        if self.mode != "mic":
            self._start_pc()
        self._thread = threading.Thread(target=self._run, name="recorder", daemon=True)
        self._thread.start()
        return True

    def _start_pc(self):
        self._direct_sounds = True
        self._pc = ProcessLoopback(lambda b: self._add("pc", b))
        if not self._pc.start():
            # older Windows: plain loopback. It already hears our soundboard in the headphones,
            # so the direct copy is left out to avoid doubling it.
            self._pc.stop()
            self._direct_sounds = False
            self._pc = DesktopCapture(lambda b: self._add("pc", b))
            self._pc.start()

    def stop(self) -> Path | None:
        """Finish the file and return its path."""
        if self._thread is None:
            return None
        self.active = False
        if self._pc is not None:
            self._pc.stop()
            self._pc = None
        self._stop.set()
        self._thread.join(timeout=5.0)
        self._thread = None
        return self.path

    @property
    def elapsed(self) -> float:
        return time.perf_counter() - self._t0 if self.active else 0.0

    @property
    def pc_error(self) -> str | None:
        return self._pc.error if self._pc is not None else None

    # ── sources (called from audio threads)

    def push_voice(self, x: np.ndarray):
        if self.active and self.mode != "others":
            self._add("voice", x)

    def push_sounds(self, x: np.ndarray):
        if self.active and self.mode != "mic" and self._direct_sounds:
            self._add("sounds", x)

    def _add(self, src: str, x: np.ndarray):
        if x.ndim == 1:
            x = x[:, None]
        with self._lock:
            n = len(x)
            now = int((time.perf_counter() - self._t0) * SR)
            pos = self._pos.get(src)
            if pos is None or pos < now - n - GAP:
                pos = now - n                  # first block, or back after a pause
            elif pos > now + GAP:
                return                         # running ahead of the clock: drop a block
            self._pos[src] = pos + n
            if pos < self._read:               # that part is already in the file
                x = x[self._read - pos:]
                pos = self._read
            if len(x) and pos + len(x) <= self._read + CAP:
                self._buf[(pos + np.arange(len(x))) % CAP] += x

    # ── writer thread: disk and MP3 work never touches the audio callbacks

    def _take(self, end: int) -> np.ndarray:
        with self._lock:
            if end - self._read > CAP - SR:    # PC slept or the disk stalled: skip, don't write silence
                skip = end - self._read - SR // 10
                self._t0 += skip / SR
                end -= skip
            n = max(0, end - self._read)
            idx = (self._read + np.arange(n)) % CAP
            out = self._buf[idx]
            self._buf[idx] = 0
            self._read += n
            return out

    def _run(self):
        try:
            while not self._stop.wait(0.1):
                block = self._take(int((time.perf_counter() - self._t0) * SR) - LAG)
                if len(block):
                    self._file.write(_limit(block))
            self._file.write(_limit(self._take(int((time.perf_counter() - self._t0) * SR))))
        except Exception as exc:
            self.error = f"{type(exc).__name__}: {exc}"
            self.active = False
        finally:
            try:
                self._file.close()
            except Exception as exc:
                self.error = self.error or f"{type(exc).__name__}: {exc}"
            self._file = None
