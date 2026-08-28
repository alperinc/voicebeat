import numpy as np
from scipy.signal import butter, sosfilt, resample

SAMPLE_RATE = 44100  # fallback; engine passes actual sr via kw


def _pitch_shift(data: np.ndarray, semitones: float) -> np.ndarray:
    if semitones == 0:
        return data.copy()
    samples  = data.flatten().astype(np.float32)
    n        = len(samples)
    factor   = 2.0 ** (semitones / 12.0)
    new_len  = max(1, int(n / factor))
    resampled = resample(samples, new_len).astype(np.float32)
    if len(resampled) < n:
        result = np.pad(resampled, (0, n - len(resampled)))
    else:
        result = resampled[:n]
    return result.reshape(data.shape)


def clean(data: np.ndarray, **kw) -> np.ndarray:
    return data.copy()


def deep_voice(data: np.ndarray, sr: int = SAMPLE_RATE, **kw) -> np.ndarray:
    shifted = _pitch_shift(data, -6)
    samples = shifted.flatten().astype(np.float32)
    sos     = butter(2, 280 / (sr / 2), "low", output="sos")
    bass    = sosfilt(sos, samples).astype(np.float32)
    return np.clip(samples + bass * 0.9, -1.0, 1.0).reshape(data.shape)


def high_pitch(data: np.ndarray, **kw) -> np.ndarray:
    return _pitch_shift(data, 5)


def low_pitch(data: np.ndarray, **kw) -> np.ndarray:
    return _pitch_shift(data, -3)


def robot(data: np.ndarray, sample_offset: int = 0, sr: int = SAMPLE_RATE, **kw) -> np.ndarray:
    samples  = data.flatten().astype(np.float32)
    n        = len(samples)
    t        = (np.arange(n) + sample_offset) / sr
    carrier  = np.sin(2 * np.pi * 80 * t).astype(np.float32)
    return np.clip(samples * carrier * 1.6, -1.0, 1.0).reshape(data.shape)


def cave(data: np.ndarray, sr: int = SAMPLE_RATE, **kw) -> np.ndarray:
    samples = data.flatten().astype(np.float32)
    n       = len(samples)
    result  = samples.copy()
    for delay_s, gain in [(0.04, 0.55), (0.09, 0.35), (0.15, 0.20)]:
        d = int(delay_s * sr)
        if d < n:
            delayed       = np.zeros(n, dtype=np.float32)
            delayed[d:]   = samples[: n - d]
            result       += delayed * gain
    return np.clip(result * 0.65, -1.0, 1.0).reshape(data.shape)


def alien(data: np.ndarray, sample_offset: int = 0, sr: int = SAMPLE_RATE, **kw) -> np.ndarray:
    shifted  = _pitch_shift(data, 8)
    samples  = shifted.flatten().astype(np.float32)
    n        = len(samples)
    t        = (np.arange(n) + sample_offset) / sr
    tremolo  = (0.5 + 0.5 * np.sin(2 * np.pi * 7 * t)).astype(np.float32)
    return np.clip(samples * tremolo, -1.0, 1.0).reshape(data.shape)


def helium(data: np.ndarray, **kw) -> np.ndarray:
    return _pitch_shift(data, 9)


EFFECTS: dict = {
    "clean":  {"func": clean,      "label": "Clean Mic",  "color": "#00d4ff", "icon": "🎙"},
    "deep":   {"func": deep_voice, "label": "Deep Voice",  "color": "#8b5cf6", "icon": "🔊"},
    "high":   {"func": high_pitch, "label": "High Pitch",  "color": "#f472b6", "icon": "🎵"},
    "robot":  {"func": robot,      "label": "Robot",       "color": "#4ade80", "icon": "🤖"},
    "cave":   {"func": cave,       "label": "Cave",        "color": "#a78bfa", "icon": "🏔"},
    "alien":  {"func": alien,      "label": "Alien",       "color": "#34d399", "icon": "👽"},
    "helium": {"func": helium,     "label": "Helium",      "color": "#fbbf24", "icon": "🎈"},
    "low":    {"func": low_pitch,  "label": "Low Pitch",   "color": "#f97316", "icon": "🎸"},
}
