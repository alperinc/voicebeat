import queue
import threading
import numpy as np
import sounddevice as sd
from scipy.signal import butter, sosfilt_zi

from .effects import EFFECTS, SAMPLE_RATE

BLOCKSIZE = 1024
CHANNELS  = 1
DTYPE     = np.float32


class _EQ:
    def __init__(self):
        nyq = SAMPLE_RATE / 2
        self.sos_low  = butter(2, 300  / nyq, "low",  output="sos")
        self.sos_mid  = butter(2, [300 / nyq, 3000 / nyq], "band", output="sos")
        self.sos_high = butter(2, 3000 / nyq, "high", output="sos")
        self._reset_zi()
        self.bass   = 1.0
        self.mid    = 0.84
        self.treble = 1.0

    def _reset_zi(self):
        self.zi_low  = sosfilt_zi(self.sos_low)
        self.zi_mid  = sosfilt_zi(self.sos_mid)
        self.zi_high = sosfilt_zi(self.sos_high)

    def set(self, bass: int, mid: int, treble: int):
        self.bass   = bass   / 50.0
        self.mid    = mid    / 50.0
        self.treble = treble / 50.0

    def process(self, samples: np.ndarray) -> np.ndarray:
        from scipy.signal import sosfilt
        low,  self.zi_low  = sosfilt(self.sos_low,  samples, zi=self.zi_low)
        mid,  self.zi_mid  = sosfilt(self.sos_mid,  samples, zi=self.zi_mid)
        high, self.zi_high = sosfilt(self.sos_high, samples, zi=self.zi_high)
        return (low * self.bass + mid * self.mid + high * self.treble).astype(DTYPE)


class AudioEngine:
    def __init__(self):
        self._lock           = threading.Lock()
        self._effect_name    = "clean"
        self._sample_offset  = 0
        self._volume         = 0.79
        self._eq             = _EQ()

        # ayrı input/output stream — host-API uyumsuzluğunu önler
        self._in_stream:      sd.InputStream  | None = None
        self._out_stream:     sd.OutputStream | None = None
        self._monitor_stream: sd.OutputStream | None = None

        # işlenmiş ses kuyruğu (input → output)
        self._proc_q:    queue.Queue = queue.Queue(maxsize=8)
        self._monitor_q: queue.Queue = queue.Queue(maxsize=8)
        self._sb_q:      queue.Queue = queue.Queue(maxsize=200)  # soundboard mix

        self._sr     = SAMPLE_RATE  # actual input sample rate (set on start)
        self._out_sr = SAMPLE_RATE

        self.is_running    = False
        self.is_monitoring = False

    # ─────────────────────────────────────────────── public

    def get_devices(self):
        """Return devices that actually open (real probe) — filters locked ones."""
        apis    = sd.query_hostapis()
        mme_idx = next((i for i, a in enumerate(apis) if a["name"] == "MME"), None)
        devices = sd.query_devices()
        inputs, outputs = [], []
        seen_in, seen_out = set(), set()

        for i, d in enumerate(devices):
            if mme_idx is not None and d.get("hostapi") != mme_idx:
                continue
            sr = int(d["default_samplerate"])
            nm = d["name"]
            if d["max_input_channels"] > 0 and nm not in seen_in:
                if self._probe(i, sr, "input"):
                    inputs.append((i, nm))
                    seen_in.add(nm)
            if d["max_output_channels"] > 0 and nm not in seen_out:
                if self._probe(i, sr, "output"):
                    outputs.append((i, nm))
                    seen_out.add(nm)
        return inputs, outputs

    @staticmethod
    def _probe(idx: int, sr: int, mode: str) -> bool:
        """Try to open and start a device briefly; return True if it works."""
        def _dummy_in(indata, *_): pass
        def _dummy_out(outdata, *_): outdata.fill(0)
        try:
            if mode == "input":
                s = sd.InputStream(device=idx, samplerate=sr, channels=1,
                                   blocksize=256, dtype="float32", callback=_dummy_in)
            else:
                s = sd.OutputStream(device=idx, samplerate=sr, channels=1,
                                    blocksize=256, dtype="float32", callback=_dummy_out)
            s.start()
            s.stop()
            s.close()
            return True
        except Exception:
            return False

    def set_effect(self, name: str):
        with self._lock:
            self._effect_name   = name
            self._sample_offset = 0

    def set_volume(self, value: int):
        self._volume = value / 100.0

    def set_eq(self, bass: int, mid: int, treble: int):
        self._eq.set(bass, mid, treble)

    def feed_soundboard(self, chunk: np.ndarray):
        """Called by SoundboardPlayer to mix a chunk into VB-Cable output."""
        try:
            self._sb_q.put_nowait(chunk.copy())
        except queue.Full:
            pass

    def start(self, input_device, output_device) -> bool | str:
        self.stop()
        # use the device's native sample rate to avoid -9997
        in_info  = sd.query_devices(input_device)
        out_info = sd.query_devices(output_device)
        self._sr = int(in_info["default_samplerate"])
        # resample output if needed
        self._out_sr = int(out_info["default_samplerate"])
        try:
            self._in_stream = sd.InputStream(
                device=input_device,
                samplerate=self._sr,
                channels=CHANNELS,
                blocksize=BLOCKSIZE,
                dtype=DTYPE,
                callback=self._in_cb,
            )
            self._out_stream = sd.OutputStream(
                device=output_device,
                samplerate=self._out_sr,
                channels=CHANNELS,
                blocksize=BLOCKSIZE,
                dtype=DTYPE,
                callback=self._out_cb,
            )
            self._in_stream.start()
            self._out_stream.start()
            self.is_running = True
            return True
        except Exception as exc:
            self._close_streams()
            return str(exc)

    def start_monitor(self, monitor_device) -> bool | str:
        self.stop_monitor()
        mon_info = sd.query_devices(monitor_device)
        mon_sr   = int(mon_info["default_samplerate"])
        try:
            self._monitor_stream = sd.OutputStream(
                device=monitor_device,
                samplerate=mon_sr,
                channels=CHANNELS,
                blocksize=BLOCKSIZE,
                dtype=DTYPE,
                callback=self._mon_cb,
            )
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
        self._drain(self._monitor_q)

    def stop(self):
        self.stop_monitor()
        self._close_streams()
        self.is_running = False

    # ─────────────────────────────────────────────── callbacks

    def _in_cb(self, indata, frames, time_info, status):
        try:
            with self._lock:
                name   = self._effect_name
                offset = self._sample_offset
                self._sample_offset += frames

            info      = EFFECTS.get(name, EFFECTS["clean"])
            processed = info["func"](indata, sample_offset=offset, sr=self._sr)

            samples = processed.flatten().astype(DTYPE)
            samples = self._eq.process(samples)
            samples = np.clip(samples * self._volume, -1.0, 1.0)

            chunk = samples.reshape(-1, CHANNELS)
            try: self._proc_q.put_nowait(chunk.copy())
            except queue.Full: pass

            if self.is_monitoring:
                try: self._monitor_q.put_nowait(chunk.copy())
                except queue.Full: pass
        except Exception:
            pass

    def _out_cb(self, outdata, frames, time_info, status):
        try:
            mic_chunk = self._proc_q.get_nowait()
        except queue.Empty:
            mic_chunk = np.zeros((frames, CHANNELS), dtype=DTYPE)

        # mix soundboard audio into VB-Cable output
        try:
            sb_chunk = self._sb_q.get_nowait()
            mixed = np.clip(mic_chunk + sb_chunk * 0.85, -1.0, 1.0)
        except queue.Empty:
            mixed = mic_chunk

        outdata[:] = mixed

    def _mon_cb(self, outdata, frames, time_info, status):
        try:
            outdata[:] = self._monitor_q.get_nowait()
        except queue.Empty:
            outdata.fill(0)

    # ─────────────────────────────────────────────── helpers

    def _close_streams(self):
        for s in (self._in_stream, self._out_stream):
            if s:
                try: s.stop(); s.close()
                except Exception: pass
        self._in_stream = self._out_stream = None
        self._drain(self._proc_q)

    @staticmethod
    def _drain(q: queue.Queue):
        while not q.empty():
            try: q.get_nowait()
            except queue.Empty: break
