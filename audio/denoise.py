"""AI noise suppression (RNNoise) + speech-only gate.

RNNoise (Xiph, BSD) is a small neural network that removes non-voice sound: keyboard clicks,
cable rubbing, fans, breathing, hum. It works on 10 ms frames (480 samples @ 48 kHz) and also
reports how likely each frame is to contain speech; we use that to fully close the mic between
words, so only your voice reaches the other side.

The DLL ships in audio/native (from the pyrnnoise wheel, Apache-2.0 wrapper / BSD RNNoise).
"""
import ctypes
import math
import os

import numpy as np

_DLL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "native", "rnnoise.dll")
_lib = None
_load_error: str | None = None


def _load():
    global _lib, _load_error
    if _lib is not None or _load_error is not None:
        return _lib
    try:
        lib = ctypes.CDLL(_DLL)
        lib.rnnoise_create.argtypes = [ctypes.c_void_p]
        lib.rnnoise_create.restype = ctypes.c_void_p
        lib.rnnoise_destroy.argtypes = [ctypes.c_void_p]
        lib.rnnoise_process_frame.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_float),
                                              ctypes.POINTER(ctypes.c_float)]
        lib.rnnoise_process_frame.restype = ctypes.c_float
        lib.rnnoise_get_frame_size.restype = ctypes.c_int
        _lib = lib
    except Exception as exc:
        _load_error = f"{type(exc).__name__}: {exc}"
    return _lib


def available() -> bool:
    return _load() is not None


class Denoiser:
    """Streaming RNNoise for arbitrary block sizes (adds one 10 ms frame of latency)."""

    SR = 48000

    def __init__(self, voice_gate: bool = True, strength: float = 1.0):
        lib = _load()
        if lib is None:
            raise RuntimeError(_load_error or "rnnoise unavailable")
        self._lib = lib
        self._st = lib.rnnoise_create(None)
        self.N = lib.rnnoise_get_frame_size()          # 480
        self._buf = np.zeros(self.N, dtype=np.float32)
        self._ptr = self._buf.ctypes.data_as(ctypes.POINTER(ctypes.c_float))
        self._in = np.zeros(0, dtype=np.float32)
        self._out = None   # primed on the first block: none if blocks are whole frames, else 1 frame
        self.voice_gate = voice_gate
        self.strength = strength                         # 0 = dry, 1 = fully denoised
        self.speech_prob = 0.0
        # speech gate: opens fast on speech, holds through short pauses, then fades out
        self._g = 1.0
        self._hold = 0
        self.HOLD_FRAMES = 20                            # 200 ms
        self.OPEN_P, self.KEEP_P = 0.60, 0.25            # hysteresis on speech probability
        self.FLOOR = 10 ** (-45 / 20)

    def close(self):
        if self._st:
            self._lib.rnnoise_destroy(self._st)
            self._st = None

    def __del__(self):
        try: self.close()
        except Exception: pass

    def _gate_curve(self, p: float) -> np.ndarray:
        if p >= self.OPEN_P or (self._hold > 0 and p >= self.KEEP_P):
            self._hold = self.HOLD_FRAMES if p >= self.OPEN_P else self._hold - 1
            target = 1.0
        elif self._hold > 0:
            self._hold -= 1
            target = 1.0
        else:
            target = self.FLOOR
        g0 = self._g
        # ~3 ms attack, ~60 ms release (per 10 ms frame)
        k = 0.05 if target > g0 else 0.85
        self._g = target + (g0 - target) * k
        return np.linspace(g0, self._g, self.N, dtype=np.float32)

    def process(self, x: np.ndarray) -> np.ndarray:
        if self._out is None:
            self._out = np.zeros(0 if len(x) % self.N == 0 else self.N, dtype=np.float32)
        self._in = np.concatenate((self._in, x.astype(np.float32)))
        frames = []
        while len(self._in) >= self.N:
            dry = self._in[:self.N]
            self._buf[:] = dry * 32768.0
            p = float(self._lib.rnnoise_process_frame(self._st, self._ptr, self._ptr))
            self.speech_prob = p
            y = self._buf / 32768.0
            if self.strength < 1.0:
                y = y * self.strength + dry * (1.0 - self.strength)
            if self.voice_gate:
                y = y * self._gate_curve(p)
            frames.append(y)
            self._in = self._in[self.N:]
        if frames:
            self._out = np.concatenate([self._out, *frames])
        n = len(x)
        out, self._out = self._out[:n], self._out[n:]
        if len(out) < n:  # cannot happen once primed, but never return a short block
            out = np.pad(out, (0, n - len(out)))
        return out.astype(np.float64)
