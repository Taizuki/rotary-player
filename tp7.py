import pygame
from mutagen.mp3 import MP3
from mutagen.id3 import ID3, APIC
from PIL import Image
from io import BytesIO
import os
import time
import soundfile as sf
import sounddevice as sd
import numpy as np
import threading

# ------------------ Config ------------------
SCREEN_WIDTH = 320
SCREEN_HEIGHT = 240
FONT_SIZE = 16
SCRUB_SPEED = 1.0
render_interval = 0.1

# ------------------ Setup ------------------
pygame.init()
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.HWSURFACE | pygame.DOUBLEBUF)
pygame.display.set_caption("Rotary Player Emulator")
font = pygame.font.SysFont(None, FONT_SIZE)
small_font = pygame.font.SysFont(None, FONT_SIZE - 2)

# ------------------ Pre-render static text ------------------
pre_rendered_text = {}
def pre_render_static_text():
    pre_rendered_text["select_playlist"] = font.render("Select playlist:", True, (255, 255, 0))
    pre_rendered_text["select_track"] = font.render("Select track:", True, (255, 255, 0))
    pre_rendered_text["now_playing"] = font.render("Now Playing:", True, (255, 255, 0))
    pre_rendered_text["no_playlists"] = font.render("No playlists found", True, (255, 0, 0))
    pre_rendered_text["no_tracks"] = font.render("No tracks found", True, (255, 0, 0))
    pre_rendered_text["no_tracks_play"] = font.render("No tracks to play", True, (255, 0, 0))
    controls = [
        "UP/DOWN: Speed",
        "LEFT/RIGHT: Seek",
        "ENTER: Play/Pause",
        "ESC: Back"
    ]
    for i, control in enumerate(controls):
        pre_rendered_text[f"control_{i}"] = small_font.render(control, True, (180, 180, 180))
pre_render_static_text()

# ------------------ Load Music & Playlists ------------------
music_folder = "music"
playlists = {}
track_metadata_cache = {}

def get_track_metadata(file_path):
    if file_path in track_metadata_cache:
        return track_metadata_cache[file_path]
    try:
        stat_info = os.stat(file_path)
        length = MP3(file_path).info.length
        name = os.path.splitext(os.path.basename(file_path))[0]
        metadata = {"length": length, "name": name, "size": stat_info.st_size, "mtime": stat_info.st_mtime}
        track_metadata_cache[file_path] = metadata
        return metadata
    except:
        return {"length": 0, "name": os.path.basename(file_path), "size": 0, "mtime": 0}

if os.path.exists(music_folder):
    for root, dirs, files in os.walk(music_folder):
        if root == music_folder:
            continue
        playlist_name = os.path.basename(root)
        tracks_in_folder = [os.path.join(root, f) for f in files if f.endswith(".mp3")]
        if tracks_in_folder:
            playlists[playlist_name] = tracks_in_folder

if playlists:
    all_tracks = []
    seen_names = set()
    for tracks in playlists.values():
        for track in tracks:
            name = os.path.splitext(os.path.basename(track))[0]
            if name not in seen_names:
                seen_names.add(name)
                all_tracks.append(track)
    playlists["All Tracks"] = all_tracks
else:
    playlists = {"Demo": ["demo.mp3"]}
    track_metadata_cache["demo.mp3"] = {"length": 180, "name": "Demo Track"}

playlist_names = list(playlists.keys())
playlist_index = 0
track_index = 0
playing = False
mode = "playlist"
playback_speed = 1.0

# ------------------ Cover Art ------------------
current_cover_surface = None
current_list_cover_index = None  # Track highlighted track for dynamic cover display

def get_cover_art(file_path):
    try:
        tags = ID3(file_path)
        for tag in tags.values():
            if isinstance(tag, APIC):
                image_data = BytesIO(tag.data)
                image = Image.open(image_data).convert("RGBA")
                return image
    except:
        pass
    return None

def pil_to_pygame(image, size=(100, 100)):
    image = image.resize(size)
    mode = image.mode
    data = image.tobytes()
    return pygame.image.fromstring(data, image.size, mode)

# ------------------ Audio Player ------------------
class AudioPlayer:
    def __init__(self):
        self.audio_data = None
        self.sample_rate = 44100
        self.current_sample = 0
        self.total_samples = 0
        self.playback_speed = 1.0
        self.playing = False
        self.stop_audio = False
        self.audio_thread = None
        self.stream = None
        self.buffer_size = 8192
        self.audio_buffer = None

    def load_audio(self, file_path):
        try:
            audio_data, sample_rate = sf.read(file_path, always_2d=False)
            if len(audio_data.shape) > 1:
                audio_data = np.mean(audio_data, axis=1)
            self.audio_data = audio_data.astype(np.float32)
            self.sample_rate = sample_rate
            self.total_samples = len(self.audio_data)
            self.current_sample = 0
            self.audio_buffer = np.zeros(self.buffer_size, dtype=np.float32)
            return True
        except Exception as e:
            print(f"Error loading audio: {e}")
            self.audio_data = np.zeros(self.sample_rate * 60, dtype=np.float32)
            self.total_samples = len(self.audio_data)
            self.current_sample = 0
            self.audio_buffer = np.zeros(self.buffer_size, dtype=np.float32)
            return False

    def get_position(self):
        if self.sample_rate > 0:
            return self.current_sample / self.sample_rate
        return 0

    def set_position(self, position):
        if self.sample_rate > 0:
            self.current_sample = int(position * self.sample_rate)
            self.current_sample = max(0, min(self.current_sample, self.total_samples))

    def play(self):
        if self.audio_data is None:
            return False
        self.stop()
        self.playing = True
        self.stop_audio = False
        try:
            self.stream = sd.OutputStream(
                samplerate=int(self.sample_rate * self.playback_speed),
                channels=1,
                blocksize=self.buffer_size,
                latency='low'
            )
            self.stream.start()
            self.audio_thread = threading.Thread(target=self._playback_loop)
            self.audio_thread.daemon = True
            self.audio_thread.start()
            return True
        except Exception as e:
            print(f"Error starting audio: {e}")
            self.playing = False
            return False

    def _playback_loop(self):
        while not self.stop_audio and self.playing:
            if self.current_sample >= self.total_samples:
                pygame.event.post(pygame.event.Event(pygame.USEREVENT))
                break
            samples_to_read = min(self.buffer_size, self.total_samples - self.current_sample)
            if samples_to_read > 0:
                np.copyto(self.audio_buffer[:samples_to_read], 
                          self.audio_data[self.current_sample:self.current_sample + samples_to_read])
                if samples_to_read < self.buffer_size:
                    self.audio_buffer[samples_to_read:] = 0
                try:
                    self.stream.write(self.audio_buffer.reshape(-1, 1))
                except Exception as e:
                    print(f"Audio write error: {e}")
                    break
                self.current_sample += samples_to_read
            else:
                break
            time.sleep(0.002)
        self.playing = False

    def stop(self):
        self.playing = False
        self.stop_audio = True
        if self.audio_thread and self.audio_thread.is_alive():
            self.audio_thread.join(timeout=0.1)
        if self.stream:
            try:
                self.stream.stop()
                self.stream.close()
            except:
                pass
            self.stream = None

    def set_speed(self, speed):
        was_playing = self.playing
        current_pos = self.get_position()
        self.stop()
        self.playback_speed = max(0.5, min(2.0, speed))
        if was_playing:
            self.set_position(current_pos)
            self.play()

audio_player = AudioPlayer()

# ------------------ Play / Stop ------------------
def play_track(index, start_pos=0):
    global track_index, playing
    track_index = index
    current_tracks = playlists[playlist_names[playlist_index]]
    if audio_player.load_audio(current_tracks[index]):
        audio_player.set_position(start_pos)
        playing = audio_player.play()
    else:
        playing = False

def stop_track():
    global playing
    audio_player.stop()
    playing = False

def set_playback_speed(speed):
    audio_player.set_speed(speed)

# ------------------ Rendering ------------------
list_surfaces = {}
list_surface_dirty = True

def render_list_to_surface():
    current_tracks = playlists[playlist_names[playlist_index]]
    surface_height = len(current_tracks) * (FONT_SIZE + 3)
    surface = pygame.Surface((SCREEN_WIDTH, surface_height))
    surface.fill((0, 0, 0))
    for i, track in enumerate(current_tracks):
        color = (255, 255, 0) if i == track_index else (255, 255, 255)
        name = get_track_metadata(track)["name"]
        if len(name) > 25:
            name = name[:22] + "..."
        text = font.render(name, True, color)
        surface.blit(text, (10, i * (FONT_SIZE + 3)))
    return surface

def render_playlist_mode():
    screen.blit(pre_rendered_text["select_playlist"], (10, 5))
    if not playlist_names:
        screen.blit(pre_rendered_text["no_playlists"], (10, 30))
        return
    start_idx = max(0, min(playlist_index - 3, len(playlist_names) - 7))
    for i in range(start_idx, min(start_idx + 7, len(playlist_names))):
        color = (255, 255, 0) if i == playlist_index else (255, 255, 255)
        name = playlist_names[i]
        if len(name) > 25:
            name = name[:22] + "..."
        text = font.render(name, True, color)
        screen.blit(text, (10, 30 + (i - start_idx) * (FONT_SIZE + 3)))
    if len(playlist_names) > 7:
        scroll_indicator = small_font.render(f"{start_idx+1}-{min(start_idx+7, len(playlist_names))} of {len(playlist_names)}", True, (200, 200, 200))
        screen.blit(scroll_indicator, (10, SCREEN_HEIGHT - 20))

def render_list_mode():
    global list_surface_dirty, current_list_cover_index, current_cover_surface
    current_tracks = playlists[playlist_names[playlist_index]]
    screen.blit(pre_rendered_text["select_track"], (10, 5))
    if not current_tracks:
        screen.blit(pre_rendered_text["no_tracks"], (10, 30))
        return
    # Update cover art dynamically for highlighted track
    if current_list_cover_index != track_index:
        cover_image = get_cover_art(current_tracks[track_index])
        if cover_image:
            current_cover_surface = pil_to_pygame(cover_image, size=(100, 100))
        else:
            current_cover_surface = None
        current_list_cover_index = track_index
    # Render list surface
    cache_key = f"{playlist_names[playlist_index]}_{track_index}"
    if list_surface_dirty or cache_key not in list_surfaces:
        list_surfaces[cache_key] = render_list_to_surface()
        list_surface_dirty = False
    start_idx = max(0, min(track_index - 3, len(current_tracks) - 7))
    visible_height = min(7, len(current_tracks)) * (FONT_SIZE + 3)
    y_offset = start_idx * (FONT_SIZE + 3)
    screen.blit(list_surfaces[cache_key], (0, 30), (0, y_offset, SCREEN_WIDTH, visible_height))
    if len(current_tracks) > 7:
        scroll_indicator = small_font.render(f"{start_idx+1}-{min(start_idx+7, len(current_tracks))} of {len(current_tracks)}", True, (200, 200, 200))
        screen.blit(scroll_indicator, (10, SCREEN_HEIGHT - 20))
    # Blit cover art
    if current_cover_surface:
        screen.blit(current_cover_surface, (SCREEN_WIDTH - 110, 30))

def render_play_mode():
    current_tracks = playlists[playlist_names[playlist_index]]
    if not current_tracks:
        screen.blit(pre_rendered_text["no_tracks_play"], (10, 10))
        return
    metadata = get_track_metadata(current_tracks[track_index])
    track_name = metadata["name"]
    track_length = metadata["length"]
    track_pos = audio_player.get_position()

    # Title
    screen.blit(pre_rendered_text["now_playing"], (10, 10))
    if len(track_name) > 25:
        track_name = track_name[:22] + "..."
    screen.blit(font.render(track_name, True, (255, 255, 255)), (10, 35))

    # Speed & status
    screen.blit(small_font.render(f"Speed: {audio_player.playback_speed:.1f}x", True, (255, 255, 255)), (10, 60))
    status = "PAUSED" if not playing else "PLAYING"
    screen.blit(small_font.render(f"Status: {status}", True, (255, 255, 255)), (10, 80))

    # Cover art
    if current_cover_surface:
        screen.blit(current_cover_surface, (SCREEN_WIDTH - 110, 30))

    # Progress bar (moved to bottom)
    bar_width = SCREEN_WIDTH - 20
    bar_top = SCREEN_HEIGHT - 30
    progress = int((track_pos / track_length) * bar_width) if track_length > 0 else 0
    pygame.draw.rect(screen, (255, 255, 255), (10, bar_top, bar_width, 12), 1)
    pygame.draw.rect(screen, (255, 255, 0), (10, bar_top, progress, 12))

    # Time
    current_minutes = int(track_pos // 60)
    current_seconds = int(track_pos % 60)
    total_minutes = int(track_length // 60)
    total_seconds = int(track_length % 60)
    screen.blit(
        small_font.render(f"{current_minutes:02}:{current_seconds:02} / {total_minutes:02}:{total_seconds:02}", True, (255, 255, 255)),
        (10, SCREEN_HEIGHT - 15)
    )

# ------------------ Main Loop ------------------
clock = pygame.time.Clock()
running = True
last_render_time = 0
last_input_time = 0
input_cooldown = 0.1

while running:
    current_time = time.time()
    if current_time - last_render_time >= render_interval:
        screen.fill((0, 0, 0))
        if mode == "playlist":
            render_playlist_mode()
        elif mode == "list":
            render_list_mode()
        elif mode == "play":
            render_play_mode()
        pygame.display.flip()
        last_render_time = current_time

    if current_time - last_input_time >= input_cooldown:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
                audio_player.stop()
            elif event.type == pygame.KEYDOWN:
                last_input_time = current_time
                if event.key == pygame.K_RETURN:
                    if mode == "playlist" and playlist_names:
                        mode = "list"
                        track_index = 0
                        list_surface_dirty = True
                    elif mode == "list":
                        current_tracks = playlists[playlist_names[playlist_index]]
                        if current_tracks:
                            mode = "play"
                            play_track(track_index)
                    elif mode == "play":
                        if playing:
                            stop_track()
                        else:
                            play_track(track_index, audio_player.get_position())
                elif event.key == pygame.K_ESCAPE:
                    if mode == "list":
                        mode = "playlist"
                    elif mode == "play":
                        stop_track()
                        mode = "list"
                        playback_speed = 1.0
                        audio_player.playback_speed = 1.0
                        list_surface_dirty = True
                elif event.key == pygame.K_UP:
                    if mode == "playlist":
                        playlist_index = max(0, playlist_index - 1)
                    elif mode == "list":
                        track_index = max(0, track_index - 1)
                        list_surface_dirty = True
                    elif mode == "play":
                        set_playback_speed(audio_player.playback_speed + 0.1)
                elif event.key == pygame.K_DOWN:
                    if mode == "playlist":
                        playlist_index = min(len(playlist_names) - 1, playlist_index + 1)
                    elif mode == "list":
                        current_tracks = playlists[playlist_names[playlist_index]]
                        track_index = min(len(current_tracks) - 1, track_index + 1)
                        list_surface_dirty = True
                    elif mode == "play":
                        set_playback_speed(audio_player.playback_speed - 0.1)
            elif event.type == pygame.USEREVENT:
                current_tracks = playlists[playlist_names[playlist_index]]
                if current_tracks:
                    track_index = (track_index + 1) % len(current_tracks)
                    play_track(track_index)

    # Scrubbing
    keys = pygame.key.get_pressed()
    if mode == "play" and (keys[pygame.K_RIGHT] or keys[pygame.K_LEFT]):
        current_tracks = playlists[playlist_names[playlist_index]]
        if current_tracks:
            track_length = get_track_metadata(current_tracks[track_index])["length"]
            current_pos = audio_player.get_position()
            if keys[pygame.K_RIGHT]:
                audio_player.set_position(min(current_pos + SCRUB_SPEED, track_length))
            if keys[pygame.K_LEFT]:
                audio_player.set_position(max(current_pos - SCRUB_SPEED, 0))

    clock.tick(10)

audio_player.stop()
pygame.quit()
