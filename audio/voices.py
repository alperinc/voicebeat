import json

from dsp.graph import VOICES_DIR, Voice

# key: (Turkish label, Turkish description, icon, color, category)
CATALOG = {
    "clean":          ("Temiz Mikrofon", "Efektsiz, doğal ses",             "🎙", "#22d3ee", "Temel"),
    "deep":           ("Kalın Ses",      "Doğal tınıda kalın ses",          "🔊", "#8b5cf6", "Perde"),
    "giant":          ("Dev",            "Devasa gırtlak, yankılı oda",     "🗿", "#a855f7", "Perde"),
    "chipmunk":       ("Sincap",         "Tiz ve hızlı çizgi film sesi",    "🐿", "#f59e0b", "Perde"),
    "baby":           ("Bebek",          "Çok ince, küçük ses",             "👶", "#f9a8d4", "Perde"),
    "male-to-female": ("Erkek → Kadın",  "Perde +4, formant +2.5",          "👩", "#ec4899", "Cinsiyet"),
    "female-to-male": ("Kadın → Erkek",  "Perde -4, formant -2.5",          "👨", "#3b82f6", "Cinsiyet"),
    "robot":          ("Robot",          "Vocoder ve metalik flanger",      "🤖", "#4ade80", "Robot"),
    "dalek":          ("Dalek",          "Cızırtılı halka modülatör",       "👾", "#10b981", "Robot"),
    "demon":          ("İblis",          "Oktav altı, distorsiyonlu salon", "😈", "#ef4444", "Canavar"),
    "alien":          ("Uzaylı",         "Dalgalı perde, parıltılı koro",   "👽", "#34d399", "Canavar"),
    "ghost":          ("Hayalet",        "Fısıltılı, yankıya boğulmuş",     "👻", "#94a3b8", "Canavar"),
    "radio":          ("Radyo",          "AM radyo, cızırtı ve parazit",    "📻", "#eab308", "Cihaz"),
    "telephone":      ("Telefon",        "Dar bantlı telefon hattı",        "☎", "#f97316", "Cihaz"),
    "megaphone":      ("Megafon",        "Boru rezonansı ve fuzz",          "📢", "#fb923c", "Cihaz"),
    "cave":           ("Mağara",         "Uzun karanlık yankı",             "🏔", "#a78bfa", "Ortam"),
    "stadium":        ("Stadyum Spikeri","Anons sistemi, uzun yankı",       "🏟", "#60a5fa", "Ortam"),
    "autotune":       ("Auto-Tune",      "Sert perde düzeltme",             "🎵", "#f472b6", "Eğlence"),
    "drunk":          ("Sarhoş",         "Rastgele kayan perde",            "🍺", "#d97706", "Eğlence"),
    "whisper":        ("Fısıltı",        "Nefesli fısıltı",                 "🤫", "#cbd5e1", "Eğlence"),
}

CATEGORIES = ["Tümü", "Temel", "Perde", "Cinsiyet", "Robot", "Canavar", "Cihaz", "Ortam", "Eğlence"]


def list_presets() -> dict[str, dict]:
    """Every voice JSON in voices/, catalogued ones first; unknown files still appear."""
    out = {}
    files = {p.stem: p for p in sorted(VOICES_DIR.glob("*.json"))}
    for key in [*CATALOG, *sorted(set(files) - set(CATALOG))]:
        if key not in files:
            continue
        spec = json.loads(files[key].read_text(encoding="utf-8"))
        label, desc, icon, color, cat = CATALOG.get(
            key, (spec.get("name", key), spec.get("description", ""), "✨", "#7c5cff", "Eğlence"))
        out[key] = {"spec": spec, "label": label, "desc": desc,
                    "icon": icon, "color": color, "category": cat}
    return out


def build_voice(spec: dict, sr: int) -> Voice:
    return Voice(spec, sr)
