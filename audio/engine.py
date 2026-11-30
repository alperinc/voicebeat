import math
import threading
import numpy as np
import sounddevice as sd
from scipy.signal import butter, sosfilt_zi, sosfilt

from .fx import Gate, SoftClip

PREFERRED_SR   = 48000
BLOCKSIZE      = 512
PREFERRED_APIS = ("Windows WASAPI", "MME")


class _EQ:
    def __init__(self, sr: int = PREFERRED_SR):
        nyq = sr / 2
        self.sos_low  = butter(2, 300  / nyq, "low",  output="sos")
        self.sos_mid  = butter(2, [300 / nyq, 3000 / nyq], "band", output="sos")
        self.sos_high = butter(2, 3000 / nyq, "high", output="sos")
        self.zi_low  = sosfilt_zi(self.sos_low)
        self.zi_mid  = sosfilt_zi(self.sos_mid)
        self.zi_high = sosfilt_zi(self.sos_high)
        self.bass, self.mid, self.treble = 1.0, 0.84, 1.0

    def set(self, bass: int, mid: int, treble: int):
        self.bass, self.mid, self.treble = bass / 50.0, mid / 50.0, treble / 50.0

    def process(self, x: np.ndarray) -> np.ndarray:
        low,  self.zi_low  = sosfilt(self.sos_low,  x, zi=self.zi_low)
        mid,  self.zi_mid  = sosfilt(self.sos_mid,  x, zi=self.zi_mid)
        high, self.zi_high = sosfilt(self.sos_high, x, zi=self.zi_high)
        return low * self.bass + mid * self.mid + high * self.treble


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
        self._eq            = _EQ()
        self._volume        = 0.79
        self._sb_volume     = 0.85
        self._input_gain    = 1.0
        self._monitor_vol   = 1.0
        self._monitor       = _MonitorBuffer(PREFERRED_SR // 5)

        self._stream         = None
        self._monitor_stream = None
        self._sound_stream   = None   # soundboard-only output while power is off
        self._sound_device   = None
        self._out_ch         = 1
        self._sounds: dict[str, np.ndarray] = {}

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

    def set_input_gain(self, value: int):
        self._input_gain = value / 100.0

    def set_monitor_volume(self, value: int):
        self._monitor_vol = value / 100.0

    def set_preferred_api(self, api: str):
        self._apis = (api, *[a for a in PREFERRED_APIS if a != api])

    @property
    def hostapi(self) -> str:
        return self._hostapi

    def set_eq(self, bass: int, mid: int, treble: int):
        self._eq.set(bass, mid, treble)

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
        self._ensure_sound_stream()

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

    def stop_sound(self, sound_id: str):
        with self._lock:
            self._sounds.pop(sound_id, None)

    # ── streams

    def _extra(self):
        return sd.WasapiSettings(auto_convert=True) if self._hostapi == "Windows WASAPI" else None

    def start(self, input_device, output_device) -> bool | str:
        self.stop()
        self._close_sound_stream()
        extra = self._extra()
        try:
            self._out_ch = min(2, sd.query_devices(output_device)["max_output_channels"])
            self._stream = sd.Stream(
                device=(input_device, output_device), samplerate=PREFERRED_SR,
                blocksize=BLOCKSIZE, channels=(1, self._out_ch), dtype="float32",
                callback=self._callback, extra_settings=(extra, extra), latency="low")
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
        self.stop_monitor()
        self._close_main()
        self.is_running = False
        self.input_level = 0.0
        self.output_level = 0.0
        with self._lock:
            self._sounds.clear()

    # ── callbacks

    def _callback(self, indata, outdata, frames, t, status):
        x = indata[:, 0].astype(np.float64) * self._input_gain
        self.input_level = float(np.sqrt(np.mean(x * x)))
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
            y = self._eq.process(y) * self._volume
            self._mix_sounds(y, frames)

        y = self._limiter.process(y).astype(np.float32)
        self.output_level = float(np.sqrt(np.mean(y * y)))
        outdata[:] = np.repeat(y[:, None], self._out_ch, axis=1)
        if self.is_monitoring:
            self._monitor.push(y)

    def _mix_sounds(self, y, frames):
        # caller holds self._lock
        if self._sounds:
            keep = {}
            for sid, s in self._sounds.items():
                n = min(frames, len(s))
                y[:n] += s[:n] * self._sb_volume
                if len(s) > n:
                    keep[sid] = s[n:]
            self._sounds = keep

    def _sound_cb(self, outdata, frames, t, status):
        y = np.zeros(frames)
        with self._lock:
            self._mix_sounds(y, frames)
        y = self._limiter.process(y).astype(np.float32)
        outdata[:] = np.repeat(y[:, None], outdata.shape[1], axis=1)

    def _monitor_cb(self, outdata, frames, t, status):
        y = self._monitor.pull(frames) * self._monitor_vol
        outdata[:] = np.repeat(y[:, None], outdata.shape[1], axis=1)

    def _close_main(self):
        if self._stream:
            try: self._stream.stop(); self._stream.close()
            except Exception: pass
            self._stream = None
