import json
from pathlib import Path

from .paths import ROOT

from .fx import (
    FX, Bitcrusher, Chain, Chorus, Compressor, Distortion, Echo, Gain, HighPass, HighShelf, Layer,
    LowPass, LowShelf, Noise, Peak, Pitch, Reverb, RingMod, Tremolo, Vocoder, Whisper, lfo, wander,
)

CUSTOM_DIR = ROOT / "custom_voices"


def _demon():
    return [Layer([[Pitch(-12, formant=-4)], [Pitch(-7, formant=-2)]], [0, -5]),
            LowShelf(160, 4), Distortion(9, -10), Reverb(0.85, 0.5, 0.3)]


# key: (label, description, icon, colour, category, builder)
CATALOG = {
    "clean":          ("Temiz Mikrofon", "Efektsiz, doğal ses",            "🎙", "#22d3ee", "Temel",
                       lambda: []),
    "deep":           ("Kalın Ses",      "4 perde aşağı, tok bas",          "🔊", "#8b5cf6", "Perde",
                       lambda: [Pitch(-4, formant=-1), LowShelf(180, 4)]),
    "giant":          ("Dev",            "7 perde aşağı, geniş gırtlak",    "🗿", "#a855f7", "Perde",
                       lambda: [Pitch(-7, formant=-3), LowShelf(140, 3), Reverb(0.5, 0.5, 0.15)]),
    "chipmunk":       ("Sincap",         "Tiz çizgi film sesi",             "🐿", "#f59e0b", "Perde",
                       lambda: [Pitch(7, keep_formants=False)]),
    "baby":           ("Bebek",          "Çok ince, küçük gırtlak",         "👶", "#f9a8d4", "Perde",
                       lambda: [Pitch(9, formant=5), HighPass(200)]),
    "male-to-female": ("Erkek → Kadın",  "Perde +5, formant +3",            "👩", "#ec4899", "Cinsiyet",
                       lambda: [HighPass(110), Pitch(5, formant=3), HighShelf(5000, 3)]),
    "female-to-male": ("Kadın → Erkek",  "Perde -5, formant -3",            "👨", "#3b82f6", "Cinsiyet",
                       lambda: [Pitch(-5, formant=-3), LowShelf(200, 3)]),
    "robot":          ("Robot",          "Filtre bankalı vocoder + flanger","🤖", "#4ade80", "Robot",
                       lambda: [Vocoder(100), Chorus(4, 1.2, 0.25, 0.4, 1), Compressor(-22, 4, makeup_db=4)]),
    "dalek":          ("Dalek",          "Cızırtılı halka modülatör",       "👾", "#10b981", "Robot",
                       lambda: [RingMod(35), HighPass(250), LowPass(3500), Distortion(6, -3)]),
    "demon":          ("İblis",          "Oktav + beşli aşağı, distorsiyon","😈", "#ef4444", "Canavar",
                       _demon),
    "alien":          ("Uzaylı",         "Dalgalı perde, parıltılı koro",   "👽", "#34d399", "Canavar",
                       lambda: [(Pitch(4, formant=2), {"semitones": lfo(3.0, 2.0, 6.0)}),
                                (RingMod(600, 0.25), {"freq": lfo(0.4, 400, 900)}),
                                Chorus(10, 3, 0.8, 0.5, 2), Gain(7)]),
    "ghost":          ("Hayalet",        "Fısıltı, titreme, derin yankı",   "👻", "#94a3b8", "Canavar",
                       lambda: [Whisper(), HighPass(300), Tremolo(0.6, 0.35), Reverb(0.92, 0.3, 0.55)]),
    "radio":          ("Radyo",          "AM radyo, cızırtı ve parazit",    "📻", "#eab308", "Cihaz",
                       lambda: [HighPass(400), LowPass(3000), Distortion(10, -2), Noise(-38)]),
    "telephone":      ("Telefon",        "Dar bantlı telefon hattı",        "☎", "#f97316", "Cihaz",
                       lambda: [HighPass(350), LowPass(3400), Bitcrusher(10, 4), Distortion(4, -1)]),
    "megaphone":      ("Megafon",        "Boru rezonansı ve fuzz",          "📢", "#fb923c", "Cihaz",
                       lambda: [HighPass(600), Peak(1800, 9, 1.2), LowPass(4500), Distortion(14, -6, hard=True)]),
    "cave":           ("Mağara",         "Geri dönen eko, karanlık yankı",  "🏔", "#a78bfa", "Ortam",
                       lambda: [Echo(260, 0.35, 0.3), Reverb(0.9, 0.6, 0.45), LowPass(5000)]),
    "stadium":        ("Stadyum Spikeri","Anons sistemi, uzun eko",         "🏟", "#60a5fa", "Ortam",
                       lambda: [HighPass(200), Peak(2500, 4), Compressor(-24, 5, makeup_db=6),
                                Echo(420, 0.3, 0.35), Reverb(0.8, 0.4, 0.3)]),
    "autotune":       ("Auto-Tune",      "Sert perde düzeltme",             "🎵", "#f472b6", "Eğlence",
                       lambda: [Pitch(0, tune=1.0, tune_speed=0.9)]),
    "drunk":          ("Sarhoş",         "Rastgele kayan perde",            "🍺", "#d97706", "Eğlence",
                       lambda: [(Pitch(0), {"semitones": wander(-2.5, 2.5, 0.6, 0.93)}),
                                Chorus(15, 5, 0.3, 0.35, 2), Gain(4)]),
    "whisper":        ("Fısıltı",        "Nefesli fısıltı",                 "🤫", "#cbd5e1", "Eğlence",
                       lambda: [Whisper(), HighPass(300)]),
}

CATEGORIES = ["Tümü", "Temel", "Perde", "Cinsiyet", "Robot", "Canavar", "Cihaz", "Ortam", "Eğlence", "Özel"]


def _load_custom() -> dict[str, dict]:
    """custom_voices/*.json → {"name": ..., "chain": [{"fx": "pitch", "semitones": -3}, ...]}"""
    out = {}
    if not CUSTOM_DIR.is_dir():
        return out
    for p in sorted(CUSTOM_DIR.glob("*.json")):
        try:
            spec = json.loads(p.read_text(encoding="utf-8"))
            items = [dict(it) for it in spec["chain"]]
            for it in items:
                if it.get("fx") not in FX:
                    raise ValueError(f"bilinmeyen efekt {it.get('fx')!r}")
        except (OSError, ValueError, KeyError, TypeError) as exc:
            print(f"{p.name} yüklenemedi: {exc}")
            continue

        def build(items=items):
            return [FX[it["fx"]](**{k: v for k, v in it.items() if k != "fx"}) for it in items]

        out[f"custom:{p.stem}"] = {
            "label": spec.get("name", p.stem), "desc": spec.get("description", "Özel ses"),
            "icon": spec.get("icon", "✨"), "color": spec.get("color", "#7c5cff"),
            "category": "Özel", "build": build, "fa": spec.get("fa_icon"),
        }
    return out


def list_presets() -> dict[str, dict]:
    presets = {key: {"label": l, "desc": d, "icon": i, "color": c, "category": cat, "build": b}
               for key, (l, d, i, c, cat, b) in CATALOG.items()}
    presets.update(_load_custom())
    return presets


def build_voice(preset: dict) -> Chain | None:
    items = preset["build"]()
    return Chain(items) if items else None
