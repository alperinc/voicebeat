import math
import threading
import numpy as np
import sounddevice as sd
from scipy.signal import sosfilt

from . import denoise
from .desktop_audio import DesktopCapture
from .fx import AutoLevel, Gate, SoftClip
from .recorder import Recorder

PREFERRED_SR   = 48000
BLOCKSIZE      = 480   # = one RNNoise frame (10 ms), so noise suppression adds no buffering
# main voice stream buffer: "low" (~10 ms) underruns whenever the UI or other threads hold the
# GIL for a moment, which is heard as cut-outs; 40 ms is still well under what people notice in chat
VOICE_LATENCY  = 0.04
PREFERRED_APIS = ("Windows WASAPI", "MME")


def _biquad(kind: str, f0: float, gain_db: float, q: float, sr: int) -> np.ndarray:
    """RBJ audio-EQ-cookbook section as an sos row: low shelf, peaking or high shelf."""
    A = 10 ** (gain_db / 40)
    w = 2 * math.pi * f0 / sr
    cw, sw = math.cos(w), math.sin(w)
    if kind == "peak":
        al = sw / (2 * q)
        b = (1 + al * A, -2 * cw, 1 - al * A)
        a = (1 + al / A, -2 * cw, 1 - al / A)
    else:
        al = sw / 2 * math.sqrt(2)          # shelf slope S = 1
        r = 2 * math.sqrt(A) * al
        if kind == "low":
            b = (A * ((A + 1) - (A - 1) * cw + r), 2 * A * ((A - 1) - (A + 1) * cw), A * ((A + 1) - (A - 1) * cw - r))
            a = ((A + 1) + (A - 1) * cw + r, -2 * ((A - 1) + (A + 1) * cw), (A + 1) + (A - 1) * cw - r)
        else:
            b = (A * ((A + 1) + (A - 1) * cw + r), -2 * A * ((A - 1) + (A + 1) * cw), A * ((A + 1) + (A - 1) * cw - r))
            a = ((A + 1) - (A - 1) * cw + r, 2 * ((A - 1) - (A + 1) * cw), (A + 1) - (A - 1) * cw - r)
    return np.array([*(v / a[0] for v in b), 1.0, a[1] / a[0], a[2] / a[0]])


class _EQ:
    """3-band voice EQ: bass shelf 200 Hz, mid peak 1.2 kHz, treble shelf 4 kHz.

    Slider 0..100 maps to -12..+12 dB; 50 = flat (exact bypass).
    """

    RANGE_DB = 12.0

    def __init__(self, sr: int = PREFERRED_SR):
        self.sr = sr
        self.zi = np.zeros((3, 2))
        self.set(50, 42, 50)

    def set(self, bass: int, mid: int, treble: int):
        db = lambda v: (v - 50) / 50 * self.RANGE_DB
        self.flat = bass == mid == treble == 50
        self.sos = np.vstack([_biquad("low", 200, db(bass), 0.707, self.sr),
                              _biquad("peak", 1200, db(mid), 0.8, self.sr),
                              _biquad("high", 4000, db(treble), 0.707, self.sr)])

    def process(self, x: np.ndarray) -> np.ndarray:
        y, self.zi = sosfilt(self.sos, x, zi=self.zi)
        return x if self.flat else y


class _MonitorBuffer:
    """Fixed-size sample ring between the main callback (writer) and the monitor (reader).

    When the reader falls behind, the oldest samples are overwritten so latency stays bounded.
    """

    def __init__(self, capacity: int):
        self.buf = np.zeros(capacity, dtype=np.float32)
        self.cap = capacity
        self.start = 0
        self.count = 0
        self.lock = threading.Lock()

    def push(self, x: np.ndarray):
        x = x[-self.cap:]
        n = len(x)
        with self.lock:
            self.buf[(self.start + self.count + np.arange(n)) % self.cap] = x
            self.count += n
            if self.count > self.cap:
                self.start = (self.start + self.count - self.cap) % self.cap
                self.count = self.cap

    def pull(self, n: int) -> np.ndarray:
        out = np.zeros(n, dtype=np.float32)
        with self.lock:
            k = min(n, self.count)
            out[:k] = self.buf[(self.start + np.arange(k)) % self.cap]
            self.start = (self.start + k) % self.cap
            self.count -= k
        return out


class AudioEngine:
    def __init__(self, preferred_api: str = PREFERRED_APIS[0]):
        self._apis    = (preferred_api, *[a for a in PREFERRED_APIS if a != preferred_api])
        self._hostapi = self._apis[-1]
        self._lock    = threading.Lock()

        self._voice         = None          # audio.fx.Chain; None = passthrough
        self.voice_enabled  = True
        self.mic_muted      = False
        self.gate_enabled   = True
        self._gate          = Gate(threshold_db=-50.0)
        self._limiter       = SoftClip(-0.5)
        self._leveler       = AutoLevel()
        self._denoiser      = None    # RNNoise; created on demand
        self.noise_suppression = False
        self.auto_level     = True
        self.xruns          = 0       # buffer under/overflows since start (diagnostics)
        self._eq            = _EQ()
        self._volume        = 0.79
        self._sb_volume     = 0.85    # soundboard → virtual cable (what others hear)
        self._sb_local_vol  = 0.25    # soundboard → your headphones (what you hear)
        self._input_gain    = 1.0
        self._monitor_vol   = 1.0
        # desktop audio: loopback capture of what the PC plays, mixed into the virtual mic
        self._desktop_buf   = _MonitorBuffer(PREFERRED_SR // 10)
        self._desktop       = DesktopCapture(self._desktop_buf.push)
        self.desktop_enabled = False
        self._desktop_vol   = 0.6
        self._monitor       = _MonitorBuffer(PREFERRED_SR // 5)

        self._stream         = None
        self._monitor_stream = None
        self._sound_stream   = None   # soundboard-only output while power is off
        self._sound_device   = None
        self._out_ch         = 1
        self._sounds: dict[str, np.ndarray] = {}
        # headphone copy of the soundboard: its own stream + volume, independent of "hear myself"
        self._local_stream = None
        self._local_device = None
        self._local_sounds: dict[str, np.ndarray] = {}
        self._local_lock   = threading.Lock()

        self.recorder      = Recorder()

        self.is_running    = False
        self.is_monitoring = False
        self.input_level   = 0.0
        self.output_level  = 0.0
        self.voice_error: str | None = None

    # ── devices

    def get_devices(self):
        apis = sd.query_hostapis()
        api_idx = None
        for pref in self._apis:
            api_idx = next((i for i, a in enumerate(apis) if a["name"] == pref), None)
            if api_idx is not None:
                self._hostapi = pref
                break
        inputs, outputs, seen_in, seen_out = [], [], set(), set()
        for i, d in enumerate(sd.query_devices()):
            if api_idx is not None and d["hostapi"] != api_idx:
                continue
            nm = d["name"]
            if d["max_input_channels"] > 0 and nm not in seen_in:
                inputs.append((i, nm)); seen_in.add(nm)
            if d["max_output_channels"] > 0 and nm not in seen_out:
                outputs.append((i, nm)); seen_out.add(nm)
        return inputs, outputs

    # ── controls

    def set_voice(self, chain):
        with self._lock:
            self._voice = chain
            self.voice_error = None

    def set_volume(self, value: int):
        self._volume = value / 100.0

    def set_soundboard_volume(self, value: int):
        self._sb_volume = value / 100.0

    def set_soundboard_local_volume(self, value: int):
        self._sb_local_vol = value / 100.0

    def set_input_gain(self, value: int):
        self._input_gain = value / 100.0

    def set_monitor_volume(self, value: int):
        self._monitor_vol = value / 100.0

    def set_desktop_audio(self, on: bool, device: str = "") -> bool:
        """Start/stop sending what the PC plays to the virtual mic. device "" = Windows default output."""
        if on:
            self._desktop_buf.pull(self._desktop_buf.cap)  # drop stale audio
            self._desktop.start(device)
            self.desktop_enabled = True
            self._ensure_sound_stream()
        else:
            self.desktop_enabled = False
            self._desktop.stop()
        return True

    def set_desktop_volume(self, value: int):
        self._desktop_vol = value / 100.0

    @property
    def desktop_error(self) -> str | None:
        return self._desktop.error

    def set_preferred_api(self, api: str):
        self._apis = (api, *[a for a in PREFERRED_APIS if a != api])

    @property
    def hostapi(self) -> str:
        return self._hostapi

    def set_eq(self, bass: int, mid: int, treble: int):
        self._eq.set(bass, mid, treble)

    def set_noise_suppression(self, on: bool) -> bool:
        """AI noise suppression (keyboard, cable rub, fans...). Returns False if unavailable."""
        if on and self._denoiser is None:
            try:
                self._denoiser = denoise.Denoiser()
            except Exception as exc:
                print("gürültü engelleme yüklenemedi:", exc)
                self.noise_suppression = False
                return False
        self.noise_suppression = bool(on)
        return True

    def set_auto_level(self, on: bool):
        self.auto_level = bool(on)

    def set_gate(self, enabled: bool, threshold_db: float | None = None):
        self.gate_enabled = enabled
        if threshold_db is not None:
            self._gate.threshold_db = float(threshold_db)

    # ── soundboard

    def play_sound(self, sound_id: str, data: np.ndarray, sr: int):
        from scipy.signal import resample_poly
        if data.ndim > 1:
            data = data.mean(axis=1)
        if sr != PREFERRED_SR:
            g = math.gcd(sr, PREFERRED_SR)
            data = resample_poly(data, PREFERRED_SR // g, sr // g)
        with self._lock:
            self._sounds[sound_id] = data.astype(np.float64)
        with self._local_lock:
            self._local_sounds[sound_id] = data.astype(np.float64)
        self._ensure_sound_stream()
        self._ensure_local_stream()

    def set_sound_device(self, device):
        """Where soundboard audio goes when the voice stream is off (the virtual cable)."""
        if device != self._sound_device:
            self._sound_device = device
            self._close_sound_stream()

    def _ensure_sound_stream(self):
        if self.is_running or self._sound_stream is not None or self._sound_device is None:
            return
        try:
            ch = min(2, sd.query_devices(self._sound_device)["max_output_channels"])
            self._sound_stream = sd.OutputStream(
                device=self._sound_device, samplerate=PREFERRED_SR, blocksize=BLOCKSIZE, channels=ch,
                dtype="float32", callback=self._sound_cb, extra_settings=self._extra(), latency="low")
            self._sound_stream.start()
        except Exception as exc:
            self._sound_stream = None
            print("soundboard çıkışı açılamadı:", exc)

    def _close_sound_stream(self):
        if self._sound_stream:
            try: self._sound_stream.stop(); self._sound_stream.close()
            except Exception: pass
            self._sound_stream = None
        if not self.is_running:
            self.output_level = 0.0

    def set_local_device(self, device):
        """Headphones the soundboard is previewed on (at the "Soundboard → Me" volume)."""
        if device != self._local_device:
            self._local_device = device
            self._close_local_stream()

    def _ensure_local_stream(self):
        if self._local_stream is not None or self._local_device is None:
            return
        try:
            ch = min(2, sd.query_devices(self._local_device)["max_output_channels"])
            self._local_stream = sd.OutputStream(
                device=self._local_device, samplerate=PREFERRED_SR, blocksize=BLOCKSIZE, channels=ch,
                dtype="float32", callback=self._local_cb, extra_settings=self._extra(), latency="low")
            self._local_stream.start()
        except Exception as exc:
            self._local_stream = None
            print("kulaklık önizlemesi açılamadı:", exc)

    def _close_local_stream(self):
        if self._local_stream:
            try: self._local_stream.stop(); self._local_stream.close()
            except Exception: pass
            self._local_stream = None

    def stop_sound(self, sound_id: str):
        with self._lock:
            self._sounds.pop(sound_id, None)
        with self._local_lock:
            self._local_sounds.pop(sound_id, None)

    # ── streams

    def _extra(self):
        return sd.WasapiSettings(auto_convert=True) if self._hostapi == "Windows WASAPI" else None

    def start(self, input_device, output_device) -> bool | str:
        self._stop_main()
        self._close_sound_stream()
        extra = self._extra()
        try:
            self._out_ch = min(2, sd.query_devices(output_device)["max_output_channels"])
            self._stream = sd.Stream(
                device=(input_device, output_device), samplerate=PREFERRED_SR,
                blocksize=BLOCKSIZE, channels=(1, self._out_ch), dtype="float32",
                callback=self._callback, extra_settings=(extra, extra), latency=VOICE_LATENCY)
            self.xruns = 0
            self._stream.start()
            self.is_running = True
            return True
        except Exception as exc:
            self._close_main()
            return str(exc)

    def start_monitor(self, monitor_device) -> bool | str:
        self.stop_monitor()
        try:
            ch = min(2, sd.query_devices(monitor_device)["max_output_channels"])
            self._monitor_stream = sd.OutputStream(
                device=monitor_device, samplerate=PREFERRED_SR, blocksize=0, channels=ch,
                dtype="float32", callback=self._monitor_cb, extra_settings=self._extra(),
                latency="low")
            self._monitor_stream.start()
            self.is_monitoring = True
            return True
        except Exception as exc:
            return str(exc)

    def stop_monitor(self):
        if self._monitor_stream:
            try: self._monitor_stream.stop(); self._monitor_stream.close()
            except Exception: pass
            self._monitor_stream = None
        self.is_monitoring = False

    def stop(self):
        self._stop_main()
        if self.desktop_enabled:  # keep desktop audio flowing to the cable while the voice is off
            self._ensure_sound_stream()

    def shutdown(self):
        self.recorder.stop()
        self.desktop_enabled = False
        self._desktop.stop()
        self._stop_main()
        self._close_sound_stream()
        self._close_local_stream()

    def _stop_main(self):
        self.stop_monitor()
        self._close_main()
        self.is_running = False
        self.input_level = 0.0
        self.output_level = 0.0
        with self._lock:
            self._sounds.clear()
        with self._local_lock:
            self._local_sounds.clear()

    # ── callbacks

    def _callback(self, indata, outdata, frames, t, status):
        if status:
            self.xruns += 1
        x = indata[:, 0].astype(np.float64) * self._input_gain
        self.input_level = float(np.sqrt(np.mean(x * x)))
        dn = self._denoiser
        if self.noise_suppression and dn is not None:
            x = dn.process(x)           # keep it running while muted so its state stays warm
        if self.mic_muted:
            x = np.zeros_like(x)
        elif self.gate_enabled:
            x = self._gate.process(x)

        with self._lock:
            y = x
            if self._voice is not None and self.voice_enabled:
                try:
                    y = self._voice.process(x)
                except Exception as exc:
                    # a broken voice must never kill the stream: drop it, pass the mic through
                    self._voice, self.voice_error, y = None, f"{type(exc).__name__}: {exc}", x
            y = self._eq.process(y)
            if self.auto_level:
                y = self._leveler.process(y)
            y = y * self._volume
            voice_only = np.clip(y, -1.0, 1.0)  # "hear myself" = just your voice; clips have their own path
            sounds = self._mix_sounds(frames)
        self.recorder.push_voice(voice_only)
        self.recorder.push_sounds(sounds)
        y = y + sounds
        self._mix_desktop(y, frames)

        y = self._limiter.process(y).astype(np.float32)
        self.output_level = float(np.sqrt(np.mean(y * y)))
        outdata[:] = np.repeat(y[:, None], self._out_ch, axis=1)
        if self.is_monitoring:
            self._monitor.push(voice_only)

    def _mix_sounds(self, frames):
        # caller holds self._lock
        y = np.zeros(frames)
        if self._sounds:
            gain = self._sb_volume
            keep = {}
            for sid, s in self._sounds.items():
                n = min(frames, len(s))
                y[:n] += s[:n] * gain
                if len(s) > n:
                    keep[sid] = s[n:]
            self._sounds = keep
        return y

    def _mix_desktop(self, y, frames):
        if self.desktop_enabled:
            y += self._desktop_buf.pull(frames) * self._desktop_vol

    def _sound_cb(self, outdata, frames, t, status):
        with self._lock:
            y = self._mix_sounds(frames)
        self.recorder.push_sounds(y)
        self._mix_desktop(y, frames)
        y = self._limiter.process(y).astype(np.float32)
        self.output_level = float(np.sqrt(np.mean(y * y)))
        outdata[:] = np.repeat(y[:, None], outdata.shape[1], axis=1)

    def _local_cb(self, outdata, frames, t, status):
        y = np.zeros(frames)
        with self._local_lock:
            if self._local_sounds:
                keep = {}
                for sid, s in self._local_sounds.items():
                    n = min(frames, len(s))
                    y[:n] += s[:n]
                    if len(s) > n:
                        keep[sid] = s[n:]
                self._local_sounds = keep
        y = np.clip(y * self._sb_local_vol, -1.0, 1.0).astype(np.float32)
        outdata[:] = np.repeat(y[:, None], outdata.shape[1], axis=1)

    def _monitor_cb(self, outdata, frames, t, status):
        y = self._monitor.pull(frames) * self._monitor_vol
        outdata[:] = np.repeat(y[:, None], outdata.shape[1], axis=1)

    def _close_main(self):
        if self._stream:
            try: self._stream.stop(); self._stream.close()
            except Exception: pass
            self._stream = None
