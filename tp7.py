import pygame
from mutagen.mp3 import MP3
import os

# ------------------ Config ------------------
SCREEN_WIDTH = 320
SCREEN_HEIGHT = 240
FONT_SIZE = 20
SCRUB_SPEED = 1.5  # seconds per frame when holding wheel keys

# ------------------ Setup ------------------
pygame.init()
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("Rotary Player Emulator")
font = pygame.font.SysFont(None, FONT_SIZE)

# ------------------ Load Music ------------------
music_folder = "music"  # adjust to your path
tracks = [os.path.join(music_folder, f) for f in os.listdir(music_folder) if f.endswith(".mp3")]
track_index = 0
track_pos = 0
playing = False
mode = "list"  # "list" or "play"

# Preload track lengths
track_lengths = []
for track in tracks:
    try:
        track_lengths.append(MP3(track).info.length)
    except:
        track_lengths.append(0)

# ------------------ Functions ------------------
def play_track(index, start_pos=0):
    global track_pos, playing
    track_pos = start_pos
    pygame.mixer.music.load(tracks[index])
    pygame.mixer.music.play(start=track_pos)
    playing = True

def stop_track():
    global playing
    pygame.mixer.music.stop()
    playing = False

# ------------------ Main Loop ------------------
clock = pygame.time.Clock()
running = True

while running:
    screen.fill((0, 0, 0))
    keys = pygame.key.get_pressed()

    # Display UI
    if mode == "list":
        for i, track in enumerate(tracks):
            color = (255, 255, 0) if i == track_index else (255, 255, 255)
            text = font.render(os.path.basename(track), True, color)
            screen.blit(text, (10, 10 + i * (FONT_SIZE + 5)))
    elif mode == "play":
        track_name = os.path.basename(tracks[track_index])
        text = font.render(f"Playing: {track_name}", True, (255, 255, 255))
        screen.blit(text, (10, 50))
        
        # Display progress bar
        bar_width = 200
        progress = int((track_pos / track_lengths[track_index]) * bar_width) if track_lengths[track_index] > 0 else 0
        pygame.draw.rect(screen, (255, 255, 255), (10, 100, bar_width, 10), 2)
        pygame.draw.rect(screen, (255, 255, 0), (10, 100, progress, 10))

        # Display playback time
        current_minutes = int(track_pos // 60)
        current_seconds = int(track_pos % 60)
        total_minutes = int(track_lengths[track_index] // 60)
        total_seconds = int(track_lengths[track_index] % 60)
        time_text = font.render(f"{current_minutes:02}:{current_seconds:02} / {total_minutes:02}:{total_seconds:02}", True, (255, 255, 255))
        screen.blit(time_text, (10, 120))

    pygame.display.flip()

    # ------------------ Events ------------------
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_RETURN:
                if mode == "list":
                    mode = "play"
                    play_track(track_index)
                elif mode == "play":
                    if playing:
                        pygame.mixer.music.pause()
                        playing = False
                    else:
                        pygame.mixer.music.unpause()
                        playing = True
            elif event.key == pygame.K_ESCAPE:
                if mode == "play":
                    stop_track()
                    mode = "list"
            elif event.key == pygame.K_UP:
                if mode == "list":
                    track_index = (track_index - 1) % len(tracks)
            elif event.key == pygame.K_DOWN:
                if mode == "list":
                    track_index = (track_index + 1) % len(tracks)

    # ------------------ Wheel Scrubbing ------------------
    if mode == "play" and playing:
        if keys[pygame.K_RIGHT]:
            track_pos += SCRUB_SPEED
            if track_pos > track_lengths[track_index]:
                track_pos = track_lengths[track_index]
            pygame.mixer.music.play(start=track_pos)
        if keys[pygame.K_LEFT]:
            track_pos -= SCRUB_SPEED
            if track_pos < 0:
                track_pos = 0
            pygame.mixer.music.play(start=track_pos)

        # Update track_pos automatically
        track_pos += clock.get_time() / 1000  # convert ms to s
        if track_pos >= track_lengths[track_index]:
            track_pos = 0
            track_index = (track_index + 1) % len(tracks)
            play_track(track_index)

    clock.tick(30)  # 30 FPS

pygame.quit()