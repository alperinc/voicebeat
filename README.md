# Voicemonk — Voice Changer & Soundboard

A real-time voice changer and soundboard for Windows. Voicemonk takes your microphone, applies a voice effect,
equalizer and noise gate, and sends the result to a virtual microphone (VB-Cable) so Discord, OBS, games or any
call app hear the changed voice. Soundboard clips are mixed into the same output.

> 🇹🇷 Windows için gerçek zamanlı ses değiştirici ve soundboard. Mikrofon sesine efekt, ekolayzer ve gürültü
> engelleyici uygular, sonucu sanal mikrofona (VB-Cable) gönderir. Discord, OBS ve oyunlar değişmiş sesi duyar;
> soundboard sesleri de aynı çıkışa karışır.

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB) ![PyQt6](https://img.shields.io/badge/UI-PyQt6-41CD52) ![Windows](https://img.shields.io/badge/platform-Windows-0078D6)

<!-- Screenshots: voice effects tab, soundboard tab -->

## Features

**Voice**
- 20 voice presets in a Turkish catalog, grouped by category: pitch (deep, giant, chipmunk, baby), gender
  (male → female, female → male), robot, monster, device (radio, telephone, megaphone), space (cave, stadium) and
  fun (auto-tune, drunk, whisper)
- 3-band equalizer: bass below 300 Hz, mid 300–3000 Hz, treble above 3000 Hz
- Noise gate with adjustable threshold and a soft limiter on the output
- "Hear myself" monitor on a separate device (headphones), with its own buffer so it does not add delay to the
  main output
- If an effect fails, the app falls back to the clean voice instead of cutting the audio

**Soundboard**
- Add MP3, WAV, OGG or FLAC files and assign a hotkey to each (e.g. `num7`, `f5`, `ctrl+1`)
- Clips play locally and are also mixed into the virtual microphone, so others hear them
- Separate volume, stop-all button, and the list is restored on the next start

**App**
- Global hotkeys that work while you are in a game:

  | Action | Default |
  |---|---|
  | Voice effect on/off | `Ctrl+Alt+F9` |
  | Hear myself on/off | `Ctrl+Alt+F10` |
  | Mute | `Ctrl+Alt+F11` |
  | Stop all sounds | `Ctrl+Alt+F12` |

- Input, output and monitor devices are remembered; the virtual cable is picked automatically on first start
- Low-latency audio: 48 kHz, 512-sample blocks, WASAPI with MME fallback for devices that stay silent under WASAPI
- Dark PyQt6 interface in Turkish

## How it works

```
Microphone ──► noise gate ──► voice effect ──► EQ ──► volume ──► limiter ──► VB-Cable (virtual mic)
                                                          ▲                    └──► monitor (headphones)
                                    soundboard clips ─────┘
```

| Module | Purpose |
|---|---|
| `audio/engine.py` | Duplex audio stream (sounddevice), EQ, gate, limiter, soundboard mixing, monitor output |
| `audio/voices.py` | Voice catalog: Turkish names, descriptions, icons, colors and categories |
| `audio/soundboard.py` | Loads clips, local playback (pygame) and resampling for the virtual mic |
| `audio/settings.py` | Settings saved as JSON with safe atomic writes |
| `ui/` | Main window, voice effects tab, soundboard tab, styles |

> The effect engine (`dsp/`) and voice preset files (`voices/`) will be added in a later update.

## Setup

1. Install Python 3.10 or newer.
2. Install [VB-Cable](https://vb-audio.com/Cable) (free virtual audio driver) and restart the computer.
3. Run `setup.bat`, or:

   ```bash
   pip install -r requirements.txt
   ```

4. Start the app with `run.bat` or `python main.py`.
5. In Discord, OBS or your game, select **CABLE Output** as the microphone.

Global hotkeys use the `keyboard` package; if they do not react inside a game running as administrator, start
Voicemonk as administrator too.
