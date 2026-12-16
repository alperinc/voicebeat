"""Voicemonk effect library.

Each effect is a stateful object that maps a mono float64 block to a block of the
same length, so a voice is a Chain of effects run in order, block after block.
"""
from __future__ import annotations

import math
import random

import numpy as np
from scipy.linalg import solve_toeplitz
from scipy.ndimage import gaussian_filter1d
from scipy.signal import lfilter

SR = 48000
TAU = 2 * math.pi


def db(v: float) -> float:
    return 10.0 ** (v / 20.0)


def _rms(x: np.ndarray) -> float:
    return float(np.sqrt(np.mean(x * x))) if len(x) else 0.0


def _chunks(n: int, step: int):
    for s in range(0, n, step):
        yield s, min(n, s + step)


class Effect:
    latency = 0

    def process(self, x: np.ndarray) -> np.ndarray:
        return x


class _Ring:
    """Power-of-two circular buffer: writes advance the head, taps read behind it."""

    def __init__(self, min_size: int):
        size = 64
        while size < min_size + 8:
            size <<= 1
        self.buf = np.zeros(size)
        self.mask = size - 1
        self.head = 0

    def write(self, x: np.ndarray):
        idx = (self.head + np.arange(len(x))) & self.mask
        self.buf[idx] = x
        self.head = (self.head + len(x)) & self.mask

    def tap(self, base: int, n: int, delay) -> np.ndarray:
        """Samples `delay` (scalar or per-sample, fractional allowed) behind base..base+n-1."""
        pos = base + np.arange(n) - delay
        i0 = np.floor(pos).astype(np.int64)
        fr = pos - i0
        a = self.buf[i0 & self.mask]
        b = self.buf[(i0 + 1) & self.mask]
        return a + (b - a) * fr


# ─────────────────────────────────────────── modulation sources

def lfo(rate: float, lo: float, hi: float):
    return lambda t: lo + (hi - lo) * 0.5 * (1 - math.cos(TAU * rate * t))


class wander:
    """Picks a new random target every `every` seconds and glides towards it."""

    def __init__(self, lo: float, hi: float, every: float = 0.5, glide: float = 0.9):
        self.lo, self.hi, self.every, self.glide = lo, hi, every, glide
        self.value = self.target = (lo + hi) / 2
        self.next_t = 0.0

    def __call__(self, t: float) -> float:
        if t >= self.next_t:
            self.target = random.uniform(self.lo, self.hi)
            self.next_t = t + self.every
        self.value = self.glide * self.value + (1 - self.glide) * self.target
        return self.value


# ─────────────────────────────────────────── containers

class Chain(Effect):
    """Effects in series. Items are effects or (effect, {attribute: modulator(t)})."""

    def __init__(self, items=()):
        self.items = [(it, {}) if isinstance(it, Effect) else it for it in items]
        self.t = 0.0

    @property
    def latency(self):
        return sum(fx.latency for fx, _ in self.items)

    def process(self, x):
        for fx, mods in self.items:
            for attr, fn in mods.items():
                setattr(fx, attr, fn(self.t))
            x = fx.process(x)
        self.t += len(x) / SR
        return x


class Delay(Effect):
    def __init__(self, samples: int):
        self.n = int(samples)
        self.ring = _Ring(self.n + 8192)
        self.latency = self.n

    def process(self, x):
        base = self.ring.head
        self.ring.write(x)
        return self.ring.tap(base, len(x), self.n)


class Layer(Effect):
    """Parallel chains summed together, padded so their latencies line up."""

    def __init__(self, branches: list[list], gains_db: list[float] | None = None):
        self.chains = [Chain(b) for b in branches]
        self.gains = [db(g) for g in (gains_db or [0.0] * len(branches))]
        self.latency = max(c.latency for c in self.chains)
        for c in self.chains:
            if c.latency < self.latency:
                c.items.append((Delay(self.latency - c.latency), {}))

    def process(self, x):
        out = np.zeros_like(x)
        for g, c in zip(self.gains, self.chains):
            out += g * c.process(x)
        return out


# ─────────────────────────────────────────── filters & level

class Filter(Effect):
    """Second-order section with coefficients from the RBJ Audio EQ Cookbook."""

    def __init__(self, kind: str, freq: float, q: float = 0.707, gain_db: float = 0.0):
        w = TAU * min(freq, SR * 0.45) / SR
        c, s = math.cos(w), math.sin(w)
        al = s / (2 * q)
        A = 10 ** (gain_db / 40)
        sq = 2 * math.sqrt(A) * al
        if kind == "lowpass":
            b, a = [(1 - c) / 2, 1 - c, (1 - c) / 2], [1 + al, -2 * c, 1 - al]
        elif kind == "highpass":
            b, a = [(1 + c) / 2, -(1 + c), (1 + c) / 2], [1 + al, -2 * c, 1 - al]
        elif kind == "bandpass":
            b, a = [al, 0.0, -al], [1 + al, -2 * c, 1 - al]
        elif kind == "peak":
            b, a = [1 + al * A, -2 * c, 1 - al * A], [1 + al / A, -2 * c, 1 - al / A]
        elif kind == "lowshelf":
            b = [A * ((A + 1) - (A - 1) * c + sq), 2 * A * ((A - 1) - (A + 1) * c),
                 A * ((A + 1) - (A - 1) * c - sq)]
            a = [(A + 1) + (A - 1) * c + sq, -2 * ((A - 1) + (A + 1) * c), (A + 1) + (A - 1) * c - sq]
        elif kind == "highshelf":
            b = [A * ((A + 1) + (A - 1) * c + sq), -2 * A * ((A - 1) + (A + 1) * c),
                 A * ((A + 1) + (A - 1) * c - sq)]
            a = [(A + 1) - (A - 1) * c + sq, 2 * ((A - 1) - (A + 1) * c), (A + 1) - (A - 1) * c - sq]
        else:
            raise ValueError(f"unknown filter kind {kind!r}")
        self.b = np.array(b) / a[0]
        self.a = np.array(a) / a[0]
        self.zi = np.zeros(2)

    def process(self, x):
        y, self.zi = lfilter(self.b, self.a, x, zi=self.zi)
        return y


def LowPass(freq, q=0.707):            return Filter("lowpass", freq, q)
def HighPass(freq, q=0.707):           return Filter("highpass", freq, q)
def BandPass(freq, q=1.0):             return Filter("bandpass", freq, q)
def Peak(freq, gain_db, q=1.0):        return Filter("peak", freq, q, gain_db)
def LowShelf(freq, gain_db, q=0.707):  return Filter("lowshelf", freq, q, gain_db)
def HighShelf(freq, gain_db, q=0.707): return Filter("highshelf", freq, q, gain_db)


class Gain(Effect):
    def __init__(self, gain_db: float):
        self.k = db(gain_db)

    def process(self, x):
        return x * self.k


class SoftClip(Effect):
    def __init__(self, ceiling_db: float = -0.5):
        self.c = db(ceiling_db)

    def process(self, x):
        return self.c * np.tanh(x / self.c)


class _Follower:
    """Sub-block level follower producing a smooth per-sample gain curve."""

    STEP = 32

    def __init__(self, attack_ms: float, release_ms: float):
        self.up = math.exp(-self.STEP / (SR * attack_ms / 1000))
        self.down = math.exp(-self.STEP / (SR * release_ms / 1000))
        self.g = 1.0

    def curve(self, x, target_of_level):
        n = len(x)
        ends, vals = [0], [self.g]
        for s, e in _chunks(n, self.STEP):
            lvl = 20 * math.log10(_rms(x[s:e]) + 1e-12)
            tgt = target_of_level(lvl)
            k = self.up if tgt > self.g else self.down
            self.g = tgt + (self.g - tgt) * k
            ends.append(e)
            vals.append(self.g)
        return np.interp(np.arange(n), ends, vals)


class Gate(Effect):
    """Closes on silence so keyboard/fan noise doesn't leak; holds open briefly between words."""

    # Speech-friendly: the level is smoothed over ~15 ms (a 0.7 ms slice dips between syllables),
    # it closes only 6 dB *below* the opening threshold (hysteresis), holds open 300 ms after the
    # last word and then only ducks by 30 dB instead of muting, so word endings never get chopped.

    def __init__(self, threshold_db=-50.0, attack_ms=2.0, release_ms=200.0, hold_ms=300.0,
                 floor_db=-30.0, hysteresis_db=6.0, detect_ms=15.0):
        self.threshold_db = threshold_db
        self.floor = db(floor_db)
        self.hyst = hysteresis_db
        self.hold_len = SR * hold_ms / 1000
        self.hold = 0.0
        self.open = False
        self.env = 0.0
        self.k = math.exp(-_Follower.STEP / (SR * detect_ms / 1000))
        self.f = _Follower(attack_ms, release_ms)

    def _target(self, lvl):
        p = 10 ** (lvl / 10)
        self.env = p if p > self.env else self.env * self.k + p * (1 - self.k)  # instant rise, smooth fall
        env_db = 10 * math.log10(self.env + 1e-12)
        if env_db > self.threshold_db or (self.open and env_db > self.threshold_db - self.hyst):
            self.open = True
            self.hold = self.hold_len
            return 1.0
        self.hold -= _Follower.STEP
        if self.hold > 0:
            return 1.0
        self.open = False
        return self.floor

    def process(self, x):
        return x * self.f.curve(x, self._target)


class Compressor(Effect):
    def __init__(self, threshold_db=-20.0, ratio=4.0, attack_ms=4.0, release_ms=90.0, makeup_db=4.0):
        self.thr, self.ratio, self.makeup = threshold_db, ratio, db(makeup_db)
        # gain *reduction* attacks when the target falls, so the follower's roles swap
        self.f = _Follower(release_ms, attack_ms)

    def process(self, x):
        def target(lvl):
            over = lvl - self.thr
            return db(-over * (1 - 1 / self.ratio)) if over > 0 else 1.0
        return x * self.f.curve(x, target) * self.makeup


class AutoLevel(Compressor):
    """Broadcast-style voice leveler: quiet speech is lifted, loud speech held back,
    so the voice reaches the other side at a steady, present level."""

    def __init__(self):
        super().__init__(threshold_db=-30.0, ratio=3.0, attack_ms=6.0, release_ms=180.0, makeup_db=9.0)


# ─────────────────────────────────────────── colour

class Distortion(Effect):
    def __init__(self, drive_db=10.0, out_db=-3.0, hard=False):
        self.drive, self.out, self.hard = db(drive_db), db(out_db), hard

    def process(self, x):
        y = x * self.drive
        y = np.clip(y, -0.6, 0.6) / 0.6 if self.hard else np.tanh(y)
        return y * self.out


class Bitcrusher(Effect):
    def __init__(self, bits=8, hold=4):
        self.levels = 2 ** (bits - 1)
        self.k = max(1, int(hold))
        self.phase = 0
        self.last = 0.0

    def process(self, x):
        n = len(x)
        pos = self.phase + np.arange(n)
        src = pos - pos % self.k - self.phase          # index of the sample being held (may be < 0)
        held = np.where(src >= 0, x[np.maximum(src, 0)], self.last)
        self.phase = (self.phase + n) % self.k
        self.last = held[-1]
        return np.round(held * self.levels) / self.levels


class RingMod(Effect):
    def __init__(self, freq=40.0, mix=1.0):
        self.freq, self.mix, self.ph = freq, mix, 0.0

    def process(self, x):
        step = TAU * self.freq / SR
        ph = self.ph + step * np.arange(len(x))
        self.ph = (self.ph + step * len(x)) % TAU
        return x * (1 - self.mix) + x * np.sin(ph) * self.mix


class Tremolo(Effect):
    def __init__(self, rate=5.0, depth=0.5):
        self.rate, self.depth, self.ph = rate, depth, 0.0

    def process(self, x):
        step = TAU * self.rate / SR
        ph = self.ph + step * np.arange(len(x))
        self.ph = (self.ph + step * len(x)) % TAU
        return x * (1 - self.depth * 0.5 * (1 + np.sin(ph)))


class Noise(Effect):
    """Adds hiss that follows the voice, so it disappears when you stop talking."""

    def __init__(self, level_db=-40.0):
        self.k = db(level_db)
        self.rng = np.random.default_rng()
        self.env = 0.0

    def process(self, x):
        self.env = 0.8 * self.env + 0.2 * min(1.0, _rms(x) * 20)
        return x + self.rng.standard_normal(len(x)) * self.k * self.env


# ─────────────────────────────────────────── time & space

class Echo(Effect):
    def __init__(self, delay_ms=250.0, feedback=0.35, mix=0.3):
        self.d = max(1, int(SR * delay_ms / 1000))
        self.fb, self.mix = feedback, mix
        self.ring = _Ring(self.d + 8192)

    def process(self, x):
        out = np.empty_like(x)
        for s, e in _chunks(len(x), self.d):    # chunks never exceed the delay, so taps read the past
            seg = x[s:e]
            wet = self.ring.tap(self.ring.head, e - s, self.d)
            self.ring.write(seg + wet * self.fb)
            out[s:e] = seg + wet * self.mix
        return out


class Chorus(Effect):
    def __init__(self, base_ms=12.0, depth_ms=4.0, rate=0.6, mix=0.5, voices=2):
        self.base, self.depth, self.rate, self.mix, self.voices = base_ms, depth_ms, rate, mix, voices
        self.ring = _Ring(int(SR * (base_ms + depth_ms) / 1000) + 8192)
        self.ph = 0.0

    def process(self, x):
        n = len(x)
        base = self.ring.head
        self.ring.write(x)
        t = self.ph + np.arange(n) * self.rate / SR
        self.ph = (self.ph + n * self.rate / SR) % 1.0
        wet = np.zeros(n)
        for v in range(self.voices):
            d_ms = self.base + self.depth * np.sin(TAU * (t + v / self.voices))
            wet += self.ring.tap(base, n, d_ms * SR / 1000)
        return x * (1 - self.mix) + wet / self.voices * self.mix


class Reverb(Effect):
    """Schroeder/Moorer topology as popularised by Freeverb: 8 damped combs + 4 allpasses."""

    COMBS = (1116, 1188, 1277, 1356, 1422, 1491, 1557, 1617)
    ALLPASSES = (556, 441, 341, 225)

    def __init__(self, room=0.8, damp=0.4, mix=0.3):
        scale = SR / 44100
        self.fb = 0.7 + 0.28 * room
        self.damp = damp
        self.mix = mix
        self.combs = [[_Ring(int(d * scale) + 8192), int(d * scale), np.zeros(1)] for d in self.COMBS]
        self.aps = [[_Ring(int(d * scale) + 8192), int(d * scale)] for d in self.ALLPASSES]

    def process(self, x):
        n = len(x)
        inp = x * 0.015
        acc = np.zeros(n)
        lp_b, lp_a = [1 - self.damp], [1, -self.damp]
        for comb in self.combs:
            ring, d, z = comb
            for s, e in _chunks(n, d):
                delayed = ring.tap(ring.head, e - s, d)
                damped, z = lfilter(lp_b, lp_a, delayed, zi=z)
                ring.write(inp[s:e] + damped * self.fb)
                acc[s:e] += delayed
            comb[2] = z
        for ring, d in self.aps:
            out = np.empty(n)
            for s, e in _chunks(n, d):
                seg = acc[s:e]
                delayed = ring.tap(ring.head, e - s, d)
                ring.write(seg + delayed * 0.5)
                out[s:e] = delayed - seg
            acc = out
        return x * (1 - self.mix * 0.5) + acc * 3.0 * self.mix


# ─────────────────────────────────────────── voice-specific

class Pitch(Effect):
    """Phase-vocoder pitch shifter with spectral-envelope (formant) control and auto-tune.

    The magnitude spectrum is split into a smooth envelope (formants) and a fine
    structure (harmonics). Harmonics are resampled by the pitch ratio, the envelope
    by the formant ratio, and phases are re-accumulated from instantaneous frequency.
    """

    def __init__(self, semitones=0.0, formant=0.0, keep_formants=True, tune=0.0, tune_speed=0.5,
                 n_fft=1536, hop=384):
        self.semitones, self.formant, self.keep_formants = semitones, formant, keep_formants
        self.tune, self.tune_speed = tune, tune_speed
        self.n_fft, self.hop = n_fft, hop
        self.win = 0.5 - 0.5 * np.cos(TAU * np.arange(n_fft) / n_fft)
        self.norm = hop / np.sum(self.win ** 2)
        self.bins = np.arange(n_fft // 2 + 1, dtype=float)
        self.advance = TAU * hop / n_fft
        self.frame = np.zeros(n_fft)
        self.pending = np.zeros(0)
        self.ola = np.zeros(n_fft)
        self.out = np.zeros(hop)         # one hop of priming keeps the output queue from underrunning
        self.prev_phase = np.zeros(len(self.bins))
        self.acc_phase = np.zeros(len(self.bins))
        self.tune_ratio = 1.0
        self.latency = n_fft
        self.p_in = self.p_out = 1e-9    # slow power trackers for level compensation
        self.makeup = 1.0

    def _f0(self, frame) -> float | None:
        spec = np.fft.rfft(frame * self.win, 2 * self.n_fft)
        ac = np.fft.irfft(np.abs(spec) ** 2)[: self.n_fft]
        if ac[0] < 1e-7:
            return None
        ac = ac / ac[0]
        lo, hi = int(SR / 900), int(SR / 70)
        seg = ac[lo:hi]
        best = float(seg.max())
        if best < 0.45:
            return None
        i = int(np.argmax(seg >= best * 0.92))   # earliest strong peak avoids octave-down errors
        while i + 1 < len(seg) and seg[i + 1] > seg[i]:
            i += 1
        if 0 < i < len(seg) - 1:
            a, b, c = seg[i - 1], seg[i], seg[i + 1]
            i += 0.5 * (a - c) / (a - 2 * b + c + 1e-12)
        return SR / (lo + i)

    def _ratio(self) -> float:
        r = 2 ** (self.semitones / 12)
        if self.tune > 0:
            f0 = self._f0(self.frame)
            want = 1.0
            if f0:
                midi = 69 + 12 * math.log2(f0 / 440)
                want = 2 ** ((round(midi) - midi) / 12 * self.tune)
            self.tune_ratio += (want - self.tune_ratio) * self.tune_speed
            r *= self.tune_ratio
        return r

    def _shift(self, spec, ratio):
        mag = np.abs(spec)
        phase = np.angle(spec)
        dev = phase - self.prev_phase - self.bins * self.advance
        dev = (dev + np.pi) % TAU - np.pi
        self.prev_phase = phase
        true_bin = self.bins + dev / self.advance

        env = np.exp(gaussian_filter1d(np.log(mag + 1e-9), 4.0, mode="nearest"))
        fine = mag / env
        src = self.bins / ratio
        fine_s = np.interp(src, self.bins, fine, right=0.0)
        freq_s = np.interp(src, self.bins, true_bin, right=0.0) * ratio

        warp = 2 ** (self.formant / 12) * (1.0 if self.keep_formants else ratio)
        env_s = np.interp(self.bins / warp, self.bins, env, right=env[-1] * 1e-3)

        self.acc_phase = (self.acc_phase + freq_s * self.advance) % TAU
        return fine_s * env_s * np.exp(1j * self.acc_phase)

    def process(self, x):
        self.pending = np.concatenate([self.pending, x])
        produced = []
        hop = self.hop
        while len(self.pending) >= hop:
            self.frame = np.concatenate([self.frame[hop:], self.pending[:hop]])
            self.pending = self.pending[hop:]
            spec = np.fft.rfft(self.frame * self.win)
            y = np.fft.irfft(self._shift(spec, self._ratio()), self.n_fft) * self.win * self.norm
            self.ola += y
            produced.append(self.ola[:hop].copy())
            self.ola = np.concatenate([self.ola[hop:], np.zeros(hop)])
        if produced:
            self.out = np.concatenate([self.out, *produced])
        y, self.out = self.out[: len(x)], self.out[len(x):]
        # envelope warping moves energy around; keep the shifted voice as loud as the input
        self.p_in = 0.95 * self.p_in + 0.05 * float(np.mean(x * x))
        self.p_out = 0.95 * self.p_out + 0.05 * float(np.mean(y * y))
        want = min(4.0, max(0.5, math.sqrt(self.p_in / (self.p_out + 1e-12))))
        self.makeup += (want - self.makeup) * 0.1
        return y * self.makeup


class Vocoder(Effect):
    """Channel vocoder: a bank of band-pass filters measures your voice and imposes it on a buzz."""

    def __init__(self, carrier_hz=100.0, bands=18, lo=120.0, hi=7000.0, buzz_noise=0.04):
        centres = np.geomspace(lo, hi, bands)
        r = (hi / lo) ** (1 / (bands - 1))
        q = math.sqrt(r) / (r - 1)
        self.mod = [BandPass(f, q) for f in centres]
        self.car = [BandPass(f, q) for f in centres]
        p = math.exp(-1 / (0.012 * SR))
        self.env_b, self.env_a = [1 - p], [1, -p]
        self.env_z = [np.zeros(1) for _ in centres]
        self.carrier_hz, self.buzz_noise = carrier_hz, buzz_noise
        self.ph = 0.0
        self.g = 1.0
        self.rng = np.random.default_rng()

    def process(self, x):
        n = len(x)
        inc = self.carrier_hz / SR
        saw = 2 * ((self.ph + inc * np.arange(n)) % 1.0) - 1
        self.ph = (self.ph + inc * n) % 1.0
        carrier = saw + self.rng.standard_normal(n) * self.buzz_noise
        out = np.zeros(n)
        for i, (fm, fc) in enumerate(zip(self.mod, self.car)):
            env, self.env_z[i] = lfilter(self.env_b, self.env_a, np.abs(fm.process(x)), zi=self.env_z[i])
            out += fc.process(carrier) * env
        want = min(60.0, _rms(x) / (_rms(out) + 1e-9))
        self.g += (want - self.g) * 0.15
        return out * self.g


class Whisper(Effect):
    """Keeps the shape of your mouth (LPC envelope) but replaces the voice with breath noise."""

    def __init__(self, order=18):
        self.order = order
        self.zi = np.zeros(order)
        self.rng = np.random.default_rng()

    def process(self, x):
        n = len(x)
        w = x * np.hanning(n)
        spec = np.fft.rfft(w, 2 * n)
        r = np.fft.irfft(np.abs(spec) ** 2)[: self.order + 1]
        if r[0] < 1e-9:
            y, self.zi = lfilter([1.0], np.r_[1.0, np.zeros(self.order)], np.zeros(n), zi=self.zi)
            return y
        r[0] *= 1.001
        tail = solve_toeplitz(r[:-1], -r[1:])
        err = max(r[0] + float(np.dot(tail, r[1:])), 0.0)
        g = math.sqrt(err / np.sum(np.hanning(n) ** 2))
        y, self.zi = lfilter([1.0], np.r_[1.0, tail], self.rng.standard_normal(n) * g, zi=self.zi)
        return y


# Names usable in custom voice JSON files (custom_voices/*.json).
FX = {
    "pitch": Pitch, "lowpass": LowPass, "highpass": HighPass, "bandpass": BandPass,
    "peak": Peak, "lowshelf": LowShelf, "highshelf": HighShelf, "gain": Gain,
    "gate": Gate, "compressor": Compressor, "distortion": Distortion,
    "bitcrusher": Bitcrusher, "ringmod": RingMod, "tremolo": Tremolo, "noise": Noise,
    "echo": Echo, "chorus": Chorus, "reverb": Reverb, "vocoder": Vocoder, "whisper": Whisper,
}
