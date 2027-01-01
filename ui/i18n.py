"""Tiny translation layer. Source strings are Turkish; EN maps them to English.

Usage: T("Ses Yükle") or T("{n} ses", n=3). Unknown strings fall through unchanged.
"""

LANGUAGES = {"en": "English", "tr": "Türkçe"}
_lang = "en"


def set_language(lang: str):
    global _lang
    _lang = lang if lang in LANGUAGES else "en"


def language() -> str:
    return _lang


def T(text: str, **kw) -> str:
    out = EN.get(text, text) if _lang == "en" else text
    return out.format(**kw) if kw else out


EN = {
    # navigation / top bar
    "Sesler": "Voices",
    "Soundboard": "Soundboard",
    "Ayarlar": "Settings",
    "Voice Beat'te ara…": "Search Voice Beat…",
    "Kurulum yardımı": "Setup help",
    "Voice Beat — Yardım": "Voice Beat — Help",
    "HELP": """<b>Setting up Voice Beat</b><br><br>
1. <b>VB-Audio Virtual Cable</b> must be installed (vb-audio.com/Cable).<br>
2. In the bottom bar: <b>Microphone</b> = your real mic, <b>Virtual Cable</b> = <i>CABLE Input</i>,
<b>Headphones</b> = your own headphones.<br>
3. Start audio with the <b>power</b> button; the big <b>microphone</b> button turns the voice effect on/off.<br>
4. In Discord / your game, pick <b>CABLE Output</b> as the input device.<br>
5. Press the <b>ear</b> button to hear yourself.<br><br>
If the level meter doesn't move: Settings → Audio → Advanced → <b>MME</b>.""",

    # control pill / footer
    "Sesi başlat / durdur": "Start / stop audio",
    "Ses değiştiriciyi aç / kapat": "Voice changer on / off",
    "Kendimi duy (kulaklıktan dinle)": "Hear myself (listen in headphones)",
    "Mikrofonu sustur": "Mute microphone",
    "Ses değiştirici: AÇIK": "Voice changer: ON",
    "Ses değiştirici: KAPALI": "Voice changer: OFF",
    "Kapalı": "Off",
    "Canlı": "Live",
    "Susturuldu": "Muted",
    "Başlatmak için güç tuşuna bas": "Press the power button to start",
    "Efekt: {name}": "Voice: {name}",
    "Efekt kapalı — doğal sesin gidiyor": "Effect off — your natural voice is sent",
    "Efekt hata verdi, temiz sese geçildi": "Effect failed, switched to clean voice",
    "MİKROFON": "MICROPHONE",
    "SANAL KABLO": "VIRTUAL CABLE",
    "KULAKLIK": "HEADPHONES",
    "Cihazları yenile": "Refresh devices",
    "Ses başlatılamadı": "Couldn't start audio",
    "{err}\n\nCihaz seçimini kontrol et veya Ayarlar → Ses → Gelişmiş'ten MME'yi dene.":
        "{err}\n\nCheck your device selection or try MME in Settings → Audio → Advanced.",
    "Kulaklık başlatılamadı": "Couldn't start headphones",

    # voices page
    "VOICE BEAT  ·  SES DEĞİŞTİRİCİ": "VOICE BEAT  ·  VOICE CHANGER",
    "Sesini Dönüştür": "Transform Your Voice",
    "{n} gerçek zamanlı efekt  ·  Discord, oyun ve yayınlar için":
        "{n} real-time effects  ·  for Discord, games and streams",
    "Rastgele Ses": "Random Voice",
    "Nasıl kurulur?": "How to set up?",
    "Aramana uyan ses bulunamadı.": "No voices match your search.",

    # categories
    "Tümü": "All", "Temel": "Basic", "Perde": "Pitch", "Cinsiyet": "Gender", "Robot": "Robot",
    "Canavar": "Monster", "Cihaz": "Devices", "Ortam": "Ambience", "Eğlence": "Fun", "Özel": "Custom",

    # voice names / descriptions
    "Temiz Mikrofon": "Clean Mic", "Efektsiz, doğal ses": "No effect, natural voice",
    "Kalın Ses": "Deep Voice", "4 perde aşağı, tok bas": "4 semitones down, full bass",
    "Dev": "Giant", "7 perde aşağı, geniş gırtlak": "7 semitones down, huge throat",
    "Sincap": "Chipmunk", "Tiz çizgi film sesi": "High-pitched cartoon voice",
    "Bebek": "Baby", "Çok ince, küçük gırtlak": "Very thin, tiny throat",
    "Erkek → Kadın": "Male → Female", "Perde +5, formant +3": "Pitch +5, formant +3",
    "Kadın → Erkek": "Female → Male", "Perde -5, formant -3": "Pitch -5, formant -3",
    "Filtre bankalı vocoder + flanger": "Filter-bank vocoder + flanger",
    "Dalek": "Dalek", "Cızırtılı halka modülatör": "Buzzing ring modulator",
    "İblis": "Demon", "Oktav + beşli aşağı, distorsiyon": "Octave + fifth down, distortion",
    "Uzaylı": "Alien", "Dalgalı perde, parıltılı koro": "Wobbling pitch, shimmering chorus",
    "Hayalet": "Ghost", "Fısıltı, titreme, derin yankı": "Whisper, tremolo, deep reverb",
    "Radyo": "Radio", "AM radyo, cızırtı ve parazit": "AM radio, crackle and static",
    "Telefon": "Telephone", "Dar bantlı telefon hattı": "Narrow-band phone line",
    "Megafon": "Megaphone", "Boru rezonansı ve fuzz": "Horn resonance and fuzz",
    "Mağara": "Cave", "Geri dönen eko, karanlık yankı": "Bouncing echo, dark reverb",
    "Stadyum Spikeri": "Stadium Announcer", "Anons sistemi, uzun eko": "PA system, long echo",
    "Auto-Tune": "Auto-Tune", "Sert perde düzeltme": "Hard pitch correction",
    "Sarhoş": "Drunk", "Rastgele kayan perde": "Randomly drifting pitch",
    "Fısıltı": "Whisper", "Nefesli fısıltı": "Breathy whisper",
    "Perili Radyo": "Haunted Radio", "Özel ses": "Custom voice",

    # side panel
    "SES": "VOICE",
    "Ses Seviyesi": "Voice Volume",
    "Bas": "Bass", "Orta": "Mid", "Tiz": "Treble",
    "Soundboard Sesi": "Soundboard Volume",
    "Soundboard → Karşı Taraf": "Soundboard → Others",
    "Soundboard → Ben": "Soundboard → Me",
    "Ses Dengeleyici": "Auto Level",
    "Kısayol kullanımda": "Shortcut in use",
    "“{key}” zaten “{name}” için kullanılıyor.": "“{key}” is already used by “{name}”.",
    "İmza": "Signature", "İmza tema": "Signature theme",
    "Yapay Zekâ Gürültü Engelleme": "AI Noise Suppression",
    "Klavye, mouse tıkı, kablo sürtünmesi, fan, nefes ve uğultuyu siler; sadece senin sesin gider. Konuşmadığında mikrofonu tamamen kapatır.":
        "Removes keyboard, mouse clicks, cable rub, fans, breathing and hum so only your voice goes through. Fully closes the mic while you're not talking.",
    "Sesini karşıya sabit, dolgun ve net bir seviyede iletir: kısık konuşma yükselir, bağırma patlamaz.":
        "Sends your voice at a steady, full and clear level: quiet speech is lifted, shouting won't blast.",
    "Karşı tarafa giden ses seviyesi (mikrofon + soundboard + masaüstü)": "Level going out to others (mic + soundboard + desktop)",
    "Soundboard seslerinin mikrofondan karşıya gidiş seviyesi": "How loud soundboard clips reach others through your mic",
    "Soundboard seslerini kulaklığında ne kadar duyacağın": "How loud you hear soundboard clips in your headphones",
    "Varsayılana Sıfırla": "Reset to default",
    "Varsayılana sıfırla": "Reset to default",

    # soundboard
    "Ses Panom": "My Soundboard",
    "Ses Yükle": "Upload sound",
    "Tümünü Durdur": "Stop all",
    "Sol tık: çal / durdur  ·  Sağ tık: kısayol, yeniden adlandır, kaldır  ·  Sesler sanal kabloya ve kulaklığına ayrı ses seviyeleriyle gider (sağ panel).":
        "Left click: play / stop  ·  Right click: shortcut, rename, remove  ·  Sounds go to the virtual cable and your headphones, each with its own volume (right panel).",
    "Güç açıkken çalışır. Kısayollar sadece numpad tuşlarıdır.":
        "Works while the power is on. Shortcuts are numpad keys only.",
    "Güç kapalı — soundboard için önce güç tuşuna bas": "Power is off — turn it on to use the soundboard",
    "{n} ses  ·  bilgisayarından istediğin sesi ekle": "{n} sounds  ·  add any sound from your computer",
    "Henüz ses yok — bilgisayarından ses ekle": "No sounds yet — add some from your computer",
    "Ses Dosyası Seç": "Choose sound files",
    "Ses Dosyaları": "Audio files",
    "Tüm Dosyalar": "All files",
    "Yüklenemedi": "Couldn't load",
    "Şu dosyalar açılamadı:": "These files couldn't be opened:",
    "Çal / Durdur": "Play / Stop",
    "Kısayol ata": "Set shortcut",
    "Yeniden adlandır": "Rename",
    "Ses adı:": "Sound name:",
    "Kaldır": "Remove",
    "Kısayol ekle": "Add shortcut",
    "Bilgisayarından ses ekle": "Add a sound from your computer",
    "Ekle": "Add",

    # hotkey dialog
    "Kısayol Ata": "Set Shortcut",
    "“{name}” için kısayol": "Shortcut for “{name}”",
    "Bir tuşa veya kombinasyona bas…": "Press a key or combination…",
    "Şu anki: {cur}  ·  İptal için Esc": "Current: {cur}  ·  Esc to cancel",
    "yok": "none",
    "Numpad'den bir tuşa bas…": "Press a numpad key…",
    "Sadece numpad tuşları: 0-9  .  +  -  *  /  Enter": "Numpad keys only: 0-9  .  +  -  *  /  Enter",
    "İptal": "Cancel",

    # settings
    "Ses": "Audio", "Genel": "General", "Kısayollar": "Shortcuts",
    "Cihazları alttaki çubuktan seçebilirsin.": "Choose your devices in the bottom bar.",
    "GİRİŞ": "INPUT", "ÇIKIŞ": "OUTPUT",
    "Mikrofon": "Microphone", "Kulaklık": "Headphones",
    "Mikrofon Kazancı": "Mic Gain",
    "Kulaklık Sesi (kendimi duy)": "Headphone Volume (hear myself)",
    "Gürültü Engelleyici": "Noise Gate",
    "Konuşmadığın anlarda klavye, fan gibi arka plan seslerini keser.":
        "Cuts background noise like keyboard and fans while you're not talking.",
    "Eşik": "Threshold",
    "Eşik dB cinsinden. Sesin kesik geliyorsa düşür (örn. -60), gürültü geçiyorsa yükselt.":
        "Threshold in dB. Lower it (e.g. -60) if your voice gets cut, raise it if noise gets through.",
    "Gelişmiş Ayarlar": "Advanced Settings",
    "Ses sürücüsü (Host API)": "Audio driver (Host API)",
    "Seviye çubuğu hareket etmiyorsa MME'yi dene. Cihaz listesi yenilenir.":
        "If the level meter doesn't move, try MME. The device list refreshes.",
    "Sistem": "System",
    "Windows ile başlat": "Launch at startup",
    "Bilgisayar açılınca Voice Beat de açılır.": "Voice Beat opens when your PC starts.",
    "Küçültülmüş başlat": "Start minimized",
    "Pencere görev çubuğunda küçük açılır.": "The window opens minimized to the taskbar.",
    "Açılışta sesi otomatik başlat": "Start audio automatically",
    "Güç tuşuna basmana gerek kalmaz.": "No need to press the power button.",
    "Dil": "Language",
    "Değişiklik uygulama yeniden başlatılınca geçerli olur.": "Changes will be applied after restarting the app.",
    "Hakkında": "About",
    "Tema": "Theme",
    "Değiştirince uygulama yeniden başlar.": "The app restarts when you change it.",
    "Açık": "Light",
    "Koyu": "Dark",
    "Koyu tema": "Dark theme",
    "Açık tema": "Light theme",
    "Masaüstü Sesi": "Desktop Audio",
    "SOUNDBOARD & MASAÜSTÜ": "SOUNDBOARD & DESKTOP",
    "Masaüstü sesi (bilgisayarda çalanı karşıya gönder)": "Desktop audio (send what your PC plays)",
    "Bilgisayarında çalan her şey (film, oyun müziği, YouTube) mikrofonunla birlikte karşıya gider.":
        "Everything your PC plays (movies, game soundtracks, YouTube) goes out together with your mic.",
    "Yakalanacak çıkış": "Capture from",
    "Varsayılan çıkış (önerilen)": "Default output (recommended)",
    "Not: Discord'daki arkadaşlarının sesi de bu çıkıştan geliyorsa onlara geri gider (yankı). Kendimi duy da açıksa kendi sesin iki kez gidebilir.":
        "Note: if your friends' Discord voices play through this output too, they'll be sent back to them (echo). With Hear myself on, your own voice may go out twice.",
    "Masaüstü sesi aç/kapa": "Desktop audio on/off",
    "Masaüstü sesi gidiyor": "Desktop audio on",
    "Masaüstü sesi + kendimi duy: yankı olabilir": "Desktop audio + hear myself: may echo",
    "Masaüstü sesi yakalanamadı": "Couldn't capture desktop audio",
    "Voice Beat'i varsayılan mikrofon yap": "Set Voice Beat as default microphone",
    "Oyunlar ve uygulamalar Voice Beat'i otomatik kullanır. Şu anki: {name}":
        "Games and apps use Voice Beat automatically. Current: {name}",
    "CABLE Output bulunamadı": "CABLE Output not found",
    "VB-Audio Virtual Cable kurulu değil gibi görünüyor.": "VB-Audio Virtual Cable doesn't seem to be installed.",
    "Elle ayarla": "Set it manually",
    "Otomatik değiştirilemedi. Açılan pencerede Kayıt sekmesinden CABLE Output'u seçip “Varsayılan yap”a bas.":
        "Couldn't change it automatically. In the window that opens, go to Recording, select CABLE Output and click “Set Default”.",
    "Voice Beat v2.0 — gerçek zamanlı ses değiştirici ve soundboard.":
        "Voice Beat v2.0 — real-time voice changer and soundboard.",
    "Ses motoru: kendi DSP kütüphanemiz (phase vocoder, vocoder, LPC, Freeverb).":
        "Audio engine: our own DSP library (phase vocoder, vocoder, LPC, Freeverb).",
    "Sanal mikrofon için VB-Audio Virtual Cable gerekir.": "VB-Audio Virtual Cable is required for the virtual mic.",
    "Yazı tipi: Poppins (SIL Open Font License).": "Font: Poppins (SIL Open Font License).",
    "İkonlar: Font Awesome Free (CC BY 4.0), qtawesome ile.": "Icons: Font Awesome Free (CC BY 4.0), via qtawesome.",
    "Sistem kısayolları": "System shortcuts",
    "Ses kısayolları": "Voice shortcuts",
    "Bu kısayollar her yerde çalışır — oyunun içindeyken bile.": "These shortcuts work everywhere — even in-game.",
    "Bir sese kısayol ata, tuşa basınca o sese geçilsin.": "Assign a shortcut to a voice to switch to it instantly.",
    "Gücü aç/kapa": "Power on/off",
    "Ses değiştirici aç/kapa": "Voice changer on/off",
    "Ses değiştirici aç": "Voice changer on",
    "Ses değiştirici kapat": "Voice changer off",
    "Rastgele ses": "Random voice",
    "Kendimi duy aç/kapa": "Hear myself on/off",
    "Kendimi duy aç": "Hear myself on",
    "Kendimi duy kapat": "Hear myself off",
    "Mikrofonu sustur aç/kapa": "Mute mic on/off",
    "Tüm sesleri durdur": "Stop all sounds",
    "Pencereyi öne getir": "Bring to front",

    # recordings
    "Kayıtlar": "Recordings",
    "Kaydı başlat / durdur": "Start / stop recording",
    "Kaydı başlat/durdur": "Recording start/stop",
    "Kaydı başlat": "Start recording",
    "Durdur  {time}": "Stop  {time}",
    "Klasörü aç": "Open folder",
    "Bütün sesler": "All sounds",
    "Sen + karşıdan gelenler + soundboard": "You + everyone you hear + soundboard",
    "Sadece benim sesim": "Only my voice",
    "Karşının duyduğu haliyle, efektli": "As others hear it, with the effect",
    "Mikrofonum hariç": "Everything but my mic",
    "Karşıdan gelenler, oyun, müzik, soundboard": "Everyone you hear, game, music, soundboard",
    "Kısayol: {key}  ·  oyundayken de çalışır.": "Shortcut: {key}  ·  works in-game too.",
    "Kısayol yok — Ayarlar → Kısayollar'dan atayabilirsin.": "No shortcut — set one in Settings → Shortcuts.",
    "Başkalarını kaydedeceksen haberleri olsun.": "Let people know if you're recording them.",
    "Henüz kayıt yok.": "No recordings yet.",
    "Eşleşen kayıt yok.": "No matching recordings.",
    "Dinle": "Play",
    "Soundboard'a ekle": "Add to soundboard",
    "Klasörde göster": "Show in folder",
    "Sil": "Delete",
    "Kaydı sil": "Delete recording",
    "“{name}” Geri Dönüşüm Kutusu'na taşınsın mı?": "Move “{name}” to the Recycle Bin?",
    "Dosya silinemedi; başka bir programda açık olabilir.": "Couldn't delete the file; it may be open in another program.",
    "Kayıt başlatılamadı": "Couldn't start recording",
    "Kayıt yarıda kesildi": "Recording was cut short",
    "Kaydedildi: {name}": "Saved: {name}",
    "Bilgisayar sesi alınamıyor": "Can't capture PC audio",
}

HELP_TR = """<b>Voice Beat kurulumu</b><br><br>
1. <b>VB-Audio Virtual Cable</b> kurulu olmalı (vb-audio.com/Cable).<br>
2. Alttaki çubukta: <b>Mikrofon</b> = gerçek mikrofonun, <b>Sanal Kablo</b> = <i>CABLE Input</i>,
<b>Kulaklık</b> = kendi kulaklığın.<br>
3. Ortadaki <b>güç</b> tuşuyla sesi başlat, büyük <b>mikrofon</b> tuşu efekti açıp kapatır.<br>
4. Discord / oyun ayarlarında giriş cihazı olarak <b>CABLE Output</b>'u seç.<br>
5. Kendi sesini duymak için <b>kulak</b> tuşuna bas.<br><br>
Seviye çubuğu hareket etmiyorsa: Ayarlar → Ses → Gelişmiş → <b>MME</b>."""


def help_text() -> str:
    return EN["HELP"] if _lang == "en" else HELP_TR
