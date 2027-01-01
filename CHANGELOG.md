# Development notes

Newest first.

## 2027-01-01

### Changed
- Soundboard shortcuts are numpad keys only. Sounds bound to a digit or `+ - * / .` move to the same numpad key;
  other soundboard shortcuts are removed and need to be set again.
- The soundboard follows the power button: nothing plays while the power is off, and turning it off stops the sound.
- A key that is already used by a sound or a system shortcut is refused for the other.

### Fixed
- Arrow keys and the number row started soundboard sounds (numpad 6 and the right arrow share one scan code).
- A held shortcut key no longer fires again and again.
- Sounds on an unplugged drive are no longer dropped from the list; they come back when the drive does.

## 2026-12-24

### New: recorder
- One button in the control bar, or **numpad `*`** (changeable in Settings → Shortcuts), starts and stops recording.
  No length limit.
- Three modes: **All sounds** (you + everyone you hear + soundboard), **Only my voice** (with the effect),
  **Everything but my mic**.
- New **Recordings** page: play, add to soundboard, show in folder, delete. Files are MP3s in `Music\Voice Beat`.
- PC audio is captured without Voice Beat's own output, so "hear myself" never puts your voice in a recording twice.

### Changed
- The soundboard plays one sound at a time: starting a new one stops the previous one.
- Signature theme: navy control bar with an ice-white mic button that turns orange when live.

### Fixed
- Voices and soundboard tiles slid under the side panel when the window was made smaller after full screen.

## 2026-12-16

- **Signature** theme (default) next to Light and Dark, and new animated banner artwork.
- AI noise suppression (RNNoise), auto level and a rewritten equalizer.
- Separate soundboard volumes for others and for yourself.
- Only one copy of the app runs at a time; one key can no longer play sounds from two copies, and assigning a key
  that another sound already uses is refused.
