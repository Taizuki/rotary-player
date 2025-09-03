# 🎧 Rotary Player Emulator

A Python-based MP3 player emulator that utilizes a rotary encoder for main navigation. This project uses **Pygame** for the graphical interface and supports keyboard-controlled (or rotary encoder-mapped) navigation and scrubbing. It’s designed for prototyping with a **Raspberry Pi Zero 2 W** and rotary encoder for physical interaction.

---

## 🚀 Features

- **Playlist navigation** from folders (auto-detects MP3s inside `music/`).
- **Track selection** and playback from nested folders.
- **ID3 metadata support** (track name, cover art).
- **Cover art display** for currently selected track and while playing.
- **Playback controls**:
  - Play / pause / stop
  - Scrub forward/backward
  - Change playback speed (0.5× to 2.0×)
- **Progress bar** and **playback time display** at bottom of screen.
- **Responsive, retro-style UI** optimized for small displays (e.g., 320x240).
- **Modular code**: easy to add physical GPIO controls (rotary encoder, buttons).

---

## Requirements

- **Python 3.7+**
- **Pygame** library
- **Mutagen** library for MP3 metadata

---

## 🎹 Keyboard Controls

- Track Navigation (List Mode):
  - UP / DOWN: Navigate track list
  - ENTER: Play selected track
  - ESC: Back to playlist view
- Playlist Selection (Playlist Mode)
  - UP / DOWN: Navigate playlists
  - ENTER: Enter selected playlist
- Playback Controls (Play Mode):
  - ENTER: Pause / resume
  - ESC: Stop and return to list
  - LEFT: Scrub backward
  - RIGHT: Scrub forward
  - UP: Increase playback speed
  - DOWN: Decrease playback speed