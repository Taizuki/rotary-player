# Rotary Player Emulator

A Python-based MP3 player emulator inspired by the Teenage Engineering TP-7. This project uses **Pygame** to provide a graphical interface and supports keyboard-controlled track navigation and scrubbing. It is designed to be prototyped with a **Raspberry Pi** and rotary encoders for physical interaction.

---

## Features

- Browse and select MP3 tracks from a folder.
- Play, pause, and stop tracks.
- Scrub forward/backward through a track using left/right arrow keys (simulating a rotary encoder).
- Display track information:
  - Track name
  - Progress bar
  - Current playback time / total track duration
- Supports a simple playlist navigation using up/down arrow keys.
- Easily adaptable to physical controls with GPIO (rotary encoder + buttons).

---

## Requirements

- **Python 3.7+**
- **Pygame** library
- **Mutagen** library for MP3 metadata

---

## Keyboard Controls

- Track Navigation (List Mode):
  - UP ARROW – Select previous track
  - DOWN ARROW – Select next track
  - ENTER – Play selected track
- Playback Controls (Play Mode):
  - ENTER – Pause / Resume playback
  - ESC – Stop playback and return to track list
  - LEFT ARROW – Scrub backward in the track
  - RIGHT ARROW – Scrub forward in the track