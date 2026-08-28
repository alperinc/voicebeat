import os
import json
import uuid
import time
import threading
import numpy as np

import pygame
import soundfile as sf
from scipy.signal import resample as scipy_resample

pygame.mixer.pre_init(44100, -16, 2, 512)
pygame.mixer.init()

TARGET_SR   = 44100
CHUNK_SIZE  = 1024


def _load_mono_f32(path: str, target_sr: int = TARGET_SR) -> np.ndarray | None:
    """Load audio file as mono float32 numpy array, resampled to target_sr."""
    try:
        data, sr = sf.read(path, dtype="float32", always_2d=False)
        if data.ndim > 1:
            data = data.mean(axis=1)
        if sr != target_sr:
            n = max(1, int(len(data) * target_sr / sr))
            data = scipy_resample(data, n).astype(np.float32)
        return data
    except Exception:
        return None


class SoundboardPlayer:
    def __init__(self, save_path: str = "soundboard_data.json"):
        self.save_path    = save_path
        self._sounds: dict[str, dict] = {}
        self._chunk_cb    = None   # callback(chunk: np.ndarray) → engine mixer

    # ─────────────────────────── engine integration

    def set_chunk_callback(self, cb):
        """Register engine callback so soundboard audio goes to VB-Cable too."""
        self._chunk_cb = cb

    # ─────────────────────────── public

    def load(self, path: str, name: str | None = None,
             key: str | None = None, sound_id: str | None = None) -> tuple[bool, str]:
        if not os.path.exists(path):
            return False, f"Dosya bulunamadı: {path}"
        sid   = sound_id or str(uuid.uuid4())
        fname = name or os.path.splitext(os.path.basename(path))[0]
        try:
            snd = pygame.mixer.Sound(path)
        except Exception as exc:
            return False, str(exc)
        audio_data = _load_mono_f32(path)
        self._sounds[sid] = {
            "path": path, "name": fname, "key": key,
            "snd": snd, "channel": None,
            "audio_data": audio_data,
            "stop_evt": None, "stream_thread": None,
        }
        return True, sid

    def toggle(self, sound_id: str):
        """Çalıyorsa durdur, duruyorsa hem kulaklıkta hem VB-Cable'da başlat."""
        entry = self._sounds.get(sound_id)
        if not entry:
            return
        ch = entry.get("channel")
        if ch is not None and ch.get_busy():
            # ── DURDUR ──
            ch.stop()
            entry["channel"] = None
            evt = entry.get("stop_evt")
            if evt:
                evt.set()
        else:
            # ── BAŞLAT ──
            entry["channel"] = entry["snd"].play()
            if self._chunk_cb and entry["audio_data"] is not None:
                self._start_stream(entry)

    def is_playing(self, sound_id: str) -> bool:
        entry = self._sounds.get(sound_id)
        if not entry:
            return False
        ch = entry.get("channel")
        return ch is not None and ch.get_busy()

    def stop(self, sound_id: str | None = None):
        if sound_id:
            entry = self._sounds.get(sound_id)
            if entry:
                entry["snd"].stop()
                entry["channel"] = None
                evt = entry.get("stop_evt")
                if evt:
                    evt.set()
        else:
            pygame.mixer.stop()
            for e in self._sounds.values():
                e["channel"] = None
                evt = e.get("stop_evt")
                if evt:
                    evt.set()

    def remove(self, sound_id: str):
        entry = self._sounds.pop(sound_id, None)
        if entry:
            entry["snd"].stop()
            evt = entry.get("stop_evt")
            if evt:
                evt.set()

    def set_keybind(self, sound_id: str, key: str | None):
        if sound_id in self._sounds:
            self._sounds[sound_id]["key"] = key

    def all_sounds(self) -> dict[str, dict]:
        return {
            sid: {"path": v["path"], "name": v["name"], "key": v["key"]}
            for sid, v in self._sounds.items()
        }

    # ─────────────────────────── streaming to engine

    def _start_stream(self, entry: dict):
        # cancel previous stream if any
        old_evt = entry.get("stop_evt")
        if old_evt:
            old_evt.set()

        stop_evt = threading.Event()
        entry["stop_evt"] = stop_evt

        def _run():
            data      = entry["audio_data"]
            interval  = CHUNK_SIZE / TARGET_SR   # seconds per chunk
            pos       = 0
            while not stop_evt.is_set() and pos < len(data):
                end   = pos + CHUNK_SIZE
                chunk = data[pos:end].copy()
                if len(chunk) < CHUNK_SIZE:
                    chunk = np.pad(chunk, (0, CHUNK_SIZE - len(chunk)))
                if self._chunk_cb:
                    self._chunk_cb(chunk.reshape(-1, 1).astype(np.float32))
                pos  += CHUNK_SIZE
                time.sleep(interval)

        t = threading.Thread(target=_run, daemon=True)
        entry["stream_thread"] = t
        t.start()

    # ─────────────────────────── persist

    def save(self):
        data = [
            {"id": sid, "path": v["path"], "name": v["name"], "key": v["key"]}
            for sid, v in self._sounds.items()
        ]
        try:
            with open(self.save_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
        except Exception:
            pass

    def restore(self):
        if not os.path.exists(self.save_path):
            return
        try:
            with open(self.save_path, encoding="utf-8") as f:
                data = json.load(f)
            for item in data:
                if os.path.exists(item["path"]):
                    self.load(item["path"], item["name"], item.get("key"), item["id"])
        except Exception:
            pass
