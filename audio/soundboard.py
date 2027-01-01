import os
import json
import uuid
import numpy as np
import pygame
import soundfile as sf

from .paths import ROOT
from math import gcd
from scipy.signal import resample_poly

pygame.mixer.pre_init(44100, -16, 2, 512)
pygame.mixer.init()

TARGET_SR = 48000  # engine rate: decoded once at load, so playback never resamples


def _load_mono_f32(path: str, target_sr: int = TARGET_SR) -> np.ndarray | None:
    try:
        data, sr = sf.read(path, dtype="float32", always_2d=False)
        if data.ndim > 1:
            data = data.mean(axis=1)
        if sr != target_sr:
            g = gcd(int(sr), target_sr)
            data = resample_poly(data, target_sr // g, int(sr) // g).astype(np.float32)
        return data
    except Exception:
        return None


class SoundboardPlayer:
    def __init__(self, save_path: str | None = None):
        self.save_path = save_path or str(ROOT / "soundboard_data.json")
        self._sounds: dict[str, dict] = {}
        self._engine  = None
        self._missing: list[dict] = []    # saved sounds whose file can't be opened now (drive unplugged)

    def set_engine(self, engine):
        """Wire to AudioEngine so soundboard audio goes to VB-Cable too."""
        self._engine = engine

    # ─────────────── public

    def load(self, path: str, name: str | None = None,
             key: str | None = None, sound_id: str | None = None) -> tuple[bool, str]:
        if not os.path.exists(path):
            return False, f"Dosya bulunamadı: {path}"
        sid   = sound_id or str(uuid.uuid4())
        fname = name or os.path.splitext(os.path.basename(path))[0]
        try:
            snd = pygame.mixer.Sound(path)
            # pygame only tracks play time (tile state); the audio itself goes through the engine
            # (cable at "Soundboard → Others", headphones at "Soundboard → Me")
            snd.set_volume(0.0)
        except Exception as exc:
            return False, str(exc)
        self._sounds[sid] = {
            "path": path, "name": fname, "key": key,
            "snd": snd, "channel": None,
            "audio_data": _load_mono_f32(path),
        }
        return True, sid

    def toggle(self, sound_id: str) -> bool:
        """Play or stop a sound. False if nothing happened because the power is off."""
        if not self._engine or not self._engine.is_running:
            return False
        entry = self._sounds.get(sound_id)
        if not entry:
            return True
        ch = entry.get("channel")
        if ch is not None and ch.get_busy():
            ch.stop()
            entry["channel"] = None
            self._engine.stop_sound(sound_id)
        else:
            self.stop()                     # one sound at a time: a new one replaces the old
            entry["channel"] = entry["snd"].play()
            if entry["audio_data"] is not None:
                self._engine.play_sound(sound_id, entry["audio_data"].copy(), TARGET_SR)
        return True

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
                if self._engine:
                    self._engine.stop_sound(sound_id)
        else:
            pygame.mixer.stop()
            for sid, e in self._sounds.items():
                e["channel"] = None
            if self._engine:
                for sid in list(self._sounds):
                    self._engine.stop_sound(sid)

    def remove(self, sound_id: str):
        entry = self._sounds.pop(sound_id, None)
        if entry:
            entry["snd"].stop()
            if self._engine:
                self._engine.stop_sound(sound_id)

    def set_keybind(self, sound_id: str, key: str | None):
        if sound_id in self._sounds:
            self._sounds[sound_id]["key"] = key

    def rename(self, sound_id: str, name: str):
        if sound_id in self._sounds:
            self._sounds[sound_id]["name"] = name

    def all_sounds(self) -> dict[str, dict]:
        return {
            sid: {"path": v["path"], "name": v["name"], "key": v["key"]}
            for sid, v in self._sounds.items()
        }

    # ─────────────── persist

    def save(self):
        data = [
            {"id": sid, "path": v["path"], "name": v["name"], "key": v["key"]}
            for sid, v in self._sounds.items()
        ] + self._missing
        try:
            with open(self.save_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
        except Exception:
            pass

    def restore(self):
        if not os.path.exists(self.save_path):
            return
        try:
            with open(self.save_path, encoding="utf-8") as f:
                data = json.load(f)
            for item in data:
                if not self.load(item["path"], item["name"], item.get("key"), item["id"])[0]:
                    self._missing.append(item)
        except Exception:
            pass
