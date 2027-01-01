<p align="center">
  <img src="docs/banner.png" alt="Voice Beat" width="100%">
</p>

<p align="center">
  <b>Open-source real-time voice changer &amp; soundboard for Windows.</b><br>
  Change your voice live in Discord, games, OBS or any call app, and blast soundboard clips into the same mic.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/platform-Windows-0078D6" alt="Windows">
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB" alt="Python">
  <img src="https://img.shields.io/badge/UI-PyQt6-41CD52" alt="PyQt6">
  <img src="https://img.shields.io/badge/latency-%E2%89%A432%20ms-ff6a00" alt="Latency">
</p>

> 🇹🇷 Windows için açık kaynaklı, gerçek zamanlı ses değiştirici ve soundboard. Mikrofonuna efekt uygular ve
> sonucu sanal mikrofona (VB-Cable) gönderir; Discord, oyunlar ve OBS değişmiş sesini duyar. Soundboard sesleri de
> aynı mikrofondan karşı tarafa gider. Arayüz İngilizce ve Türkçe.

![Voices](docs/screenshots/voices-signature.png)

## Features

### 🎙 Voice changer
- **21 real-time voices** in 9 categories: Deep, Giant, Chipmunk, Baby, Male → Female, Female → Male, Robot,
  Dalek, Demon, Alien, Ghost, Radio, Telephone, Megaphone, Cave, Stadium Announcer, Auto-Tune, Drunk, Whisper and more.
- **Own DSP engine** for every voice effect, with no heavy downloads:
  - Phase-vocoder pitch shifter with formant control.
  - Auto-tune.
  - Filter-bank vocoder.
  - LPC whisper.
  - Freeverb-style reverb.
  - Echo, chorus, ring modulator, bitcrusher, distortion and compressor.
- **Low latency**: 48 kHz with 10 ms blocks. Pitch voices add at most ~32 ms; noise suppression adds ~20 ms.
- **AI noise suppression** ([RNNoise](https://github.com/xiph/rnnoise)): removes keyboard, mouse clicks, cable rub,
  fans and hum, and fully closes the mic between sentences, so only your voice goes through.
- **Auto level**: quiet speech is lifted and shouting is held back, so your voice arrives steady and clear.
- **3-band EQ** (±12 dB shelves and mid peak), voice volume, mic gain and a speech-friendly **noise gate**.
- **Hear myself** monitor on your headphones without adding delay to the main output.
- **Custom voices** from simple JSON files, no code needed (see below).

### 🔊 Soundboard
![Soundboard](docs/screenshots/soundboard-signature.png)

- Add any **MP3, WAV, OGG or FLAC** from your computer, several at once.
- Clips play in your headphones **and go to the virtual mic**, so the other side hears them exactly like your voice.
  The soundboard follows the **power** button: power off means no sounds, and turning it off stops what is playing.
- **Two separate volumes**: *Soundboard → Others* (what they hear) and *Soundboard → Me* (what you hear).
  Blast a track to the lobby at 100% while you listen at 25%.
- Per-sound **global hotkeys on the numpad** (`0-9 . + - * / Enter`). The number row and the arrow keys never trigger a
  sound. Rename, remove and stop all.

### 🖥 Desktop audio
- Send **whatever your PC plays** (a movie, a game soundtrack, YouTube) to the other side together with your voice
  and the soundboard, with its own volume slider. Uses WASAPI loopback, no extra cables.

### 🎨 Three themes
- **Signature** (default): navy frame with a sound-wave pattern, dark artwork banners and orange accents.
- **Light**: warm cream and peach. **Dark**: deep black.
- Switch with the theme button in the top bar or in Settings → General.

### ⏺️ Recorder
- One button (or **numpad `*`** by default) starts recording, the same one stops it. No length limit.
- Three modes: **All sounds** (you + everyone you hear + soundboard), **Only my voice** (with the effect),
  **Everything but my mic**.
- Saved as MP3 in `Music\Voice Beat`; play, delete or add a recording to the soundboard in one click.
- Recording your voice needs the power on, so it is switched on if it was off.

### ⌨️ Global shortcuts
![Shortcuts](docs/screenshots/settings-shortcuts-signature.png)

- **13 system shortcuts** work everywhere, even in-game:
  - Power, voice changer on / off / toggle
  - Hear myself on / off / toggle
  - Mute, stop all sounds
  - Start / stop recording
  - Desktop audio, random voice, bring to front
- **Voice shortcuts**: bind a key to any voice to switch to it instantly.
- Click **Add shortcut** and press the key or combination you want. Numpad keys are told apart from the number row.

### ⚙️ Settings
| Audio | General |
|---|---|
| ![Audio settings](docs/screenshots/settings-audio-signature.png) | ![General settings](docs/screenshots/settings-general-signature.png) |

**Audio tab**
- Live input and output level meters.
- Mic gain and headphone volume.
- AI noise suppression, noise gate threshold and auto level.
- Desktop audio on / off and capture device.
- Audio driver switch (WASAPI / MME / DirectSound).

**General tab**
- **Set Voice Beat as default microphone** in one click; your previous mic comes back when you turn it off.
- Launch at startup and start minimized.
- Start audio automatically.
- Language: English / Türkçe.
- Theme: Signature / Light / Dark.

See [CHANGELOG.md](CHANGELOG.md) for the development notes.

## Quick start

1. Install **[VB-Audio Virtual Cable](https://vb-audio.com/Cable)** (free) and restart your PC.
2. Run Voice Beat:
   - **From source**: install Python 3.10+, run `setup.bat` (or `pip install -r requirements.txt`), then
     `run.bat` / `python main.py`.
   - **As an .exe**: run `build.bat`, then start `dist\Voice Beat\Voice Beat.exe`.
3. Pick your devices in the bottom bar:
   - **Microphone** = your real mic
   - **Virtual Cable** = `CABLE Input`
   - **Headphones** = your headset
4. Press the **power** button. The big **mic** button toggles the voice effect.
5. In Discord or your game, select **`CABLE Output`** as the input device, or enable *Set Voice Beat as default
   microphone* in Settings → General.

**Discord tips**
- Turn off **Noise Suppression (Krisp)** and **Echo Cancellation**. Discord treats music and effects as noise and filters them out.
- Use **Voice Activity** instead of Push-to-Talk if you want soundboard clips to go through without holding a key.

If the level meter doesn't move, switch the driver to **MME** in Settings → Audio → Advanced.
Global hotkeys use the `keyboard` package. If they don't react inside a game running as administrator, run
Voice Beat as administrator too.

## How it works

```
Microphone ─► gain ─► RNNoise ─► gate ─► voice chain ─► EQ ─► auto level ─► volume ─┬─► limiter ─► CABLE Input ══► "CABLE Output" mic
                       │                                                             │                         (Discord / games / OBS)
                       │                       soundboard clips (Others volume) ─────┤
                       │                       desktop audio (WASAPI loopback) ──────┘
                       └─► … ─► Hear-myself monitor (your voice only)
                               soundboard clips (Me volume) ─► headphones
```

| Path | Purpose |
|---|---|
| `audio/fx.py` | DSP library: biquads, pitch/formant shifter, vocoder, LPC whisper, reverb, echo, chorus, dynamics… |
| `audio/voices.py` | Voice catalog and loader for custom JSON voices |
| `audio/engine.py` | Duplex WASAPI stream, EQ, gate, leveler, limiter, soundboard / desktop mixing, monitor and headphone outputs |
| `audio/denoise.py` | RNNoise wrapper (DLL in `audio/native`) with a speech-probability gate |
| `audio/desktop_audio.py` | WASAPI loopback capture of what the PC plays |
| `audio/recorder.py` | Mixes voice, soundboard and PC audio onto one timeline and streams it to MP3 |
| `audio/process_loopback.py` | Captures what the PC plays except Voice Beat itself (Windows 10 2004+) |
| `audio/soundboard.py` | Clip loading, local playback, routing to the virtual mic |
| `audio/default_mic.py` | Reads / sets the Windows default recording device |
| `ui/hotkeys.py` | Global shortcuts; tells numpad keys apart from the number row and the arrows |
| `ui/` | PyQt6 interface: voices, soundboard, settings, side panel, custom painted widgets, i18n |
| `assets/` | Logos, fonts, banners, voice avatars and soundboard tile art (all replaceable) |

## Custom voices

Drop a JSON file into `custom_voices/` and it shows up under the **Custom** category:

```json
{
  "name": "Haunted Radio",
  "description": "Deep + radio + reverb",
  "color": "#7c5cff",
  "chain": [
    {"fx": "pitch", "semitones": -3, "formant": -2},
    {"fx": "bandpass", "freq": 1500, "q": 0.8},
    {"fx": "ringmod", "freq": 45, "mix": 0.4},
    {"fx": "reverb", "room": 0.85, "mix": 0.35},
    {"fx": "gain", "gain_db": 6}
  ]
}
```

Available effects: `pitch`, `lowpass`, `highpass`, `bandpass`, `peak`, `lowshelf`, `highshelf`, `gain`, `gate`,
`compressor`, `distortion`, `bitcrusher`, `ringmod`, `tremolo`, `noise`, `echo`, `chorus`, `reverb`, `vocoder`,
`whisper`.

## Make it yours

Everything visual lives in `assets/` and can be swapped without touching code. See
[`assets/TASARIM_REHBERI.txt`](assets/TASARIM_REHBERI.txt) for the full list.

| What | Where | Notes |
|---|---|---|
| Banners | `assets/yeni assets/voices-walkman.png`, `soundboard-kulaklık.png`, `kücük banner.png` | Transparent PNG artwork; the voices disc animates |
| Voice avatars | `assets/voices/<voice-key>.png` | Transparent PNG. The app paints a grey disc, or orange when the voice is selected. |
| Soundboard tiles | `assets/tiles/default.png` or `assets/tiles/<sound name>.png` | Applies to all sounds, or to one sound by name |

Prompts for generating voice avatars with an image AI are in
[`assets/voices/PROMPTLAR.md`](assets/voices/PROMPTLAR.md).

## Credits

- Font: [Poppins](https://fonts.google.com/specimen/Poppins), SIL Open Font License.
- Icons: [Font Awesome Free](https://fontawesome.com) (CC BY 4.0), via [QtAwesome](https://github.com/spyder-ide/qtawesome).
- Noise suppression: [RNNoise](https://github.com/xiph/rnnoise) (BSD) by Xiph.Org / Jean-Marc Valin; Windows build
  from [pyrnnoise](https://github.com/pengzhendong/pyrnnoise) (Apache-2.0).
- Virtual microphone: [VB-Audio Virtual Cable](https://vb-audio.com/Cable), installed separately.
- Built with PyQt6, sounddevice, soundcard, NumPy, SciPy, pygame-ce and keyboard.
