# Development notes

Newest first.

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
