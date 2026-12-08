import argparse
import pygame
import os
import time
import random
from moviepy.editor import VideoFileClip
import numpy as np

def load_media(folder):
    exts = ('.png', '.jpg', '.jpeg', '.bmp', '.gif', '.mp4', '.mov', '.avi')
    files = [f for f in os.listdir(folder) if f.lower().endswith(exts)]
    # Randomize the order of files
    random.shuffle(files)
    return [os.path.join(folder, f) for f in files]

def play_video(screen, clip, slide_duration, hold_duration=10):
    clock = pygame.time.Clock()
    start_time = time.time()

    clip_w, clip_h = clip.size
    pan_x = 0
    pan_speed = 25  # pixels per second
    pan_finished = False
    pan_end_time = None

    for frame in clip.iter_frames(fps=30, dtype="uint8"):
        for event in pygame.event.get():
            if event.type == pygame.QUIT or (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
                return False

        # Read the screen size every frame so the video follows window resizes.
        # Scale to fit screen height while maintaining aspect ratio.
        screen_w, screen_h = screen.get_size()
        new_w = int(clip_w * screen_h / clip_h)
        new_h = screen_h

        # If scaled video wider than screen, pan horizontally
        pan_needed = new_w > screen_w
        max_pan = max(0, new_w - screen_w)
        pan_x = min(pan_x, max_pan)

        # Convert frame (numpy array) to pygame surface
        frame_surface = pygame.surfarray.make_surface(np.flipud(np.rot90(frame)))
        
        # Scale the frame surface using pygame instead of moviepy
        scaled_surface = pygame.transform.smoothscale(frame_surface, (new_w, new_h))

        if pan_needed and pan_x < max_pan:
            pan_x += pan_speed * clock.get_time() / 1000.0
            pan_x = min(pan_x, max_pan)  # Ensure we don't overshoot
            
            # Check if panning just finished
            if pan_x >= max_pan and not pan_finished:
                pan_finished = True
                pan_end_time = time.time()
        elif not pan_needed:
            pan_x = 0
            if not pan_finished:
                pan_finished = True
                pan_end_time = time.time()

        screen.fill((0, 0, 0))
        screen.blit(scaled_surface, (-int(pan_x), 0))
        pygame.display.flip()
        clock.tick(30)

        # Check if we should exit - either slide duration exceeded or hold time after panning finished
        current_time = time.time()
        if current_time - start_time > slide_duration + hold_duration:
            break

    return True

WINDOWED_SIZE = (1280, 720)

def main(folder, slide_duration=5, hold_duration=10, display=None, windowed=False):
    pygame.init()

    for i, (w, h) in enumerate(pygame.display.get_desktop_sizes()):
        print(f"Display {i}: {w}x{h}")

    # Without `display`, pygame opens the window on the display under the mouse.
    display_kwargs = {} if display is None else {"display": display}
    if windowed:
        # A normal window stays put when switching desktops (Spaces), whereas a
        # fullscreen one gets minimized. The slideshow follows window resizes.
        screen = pygame.display.set_mode(WINDOWED_SIZE, pygame.RESIZABLE, **display_kwargs)
    else:
        # Size (0, 0) makes pygame use the desktop resolution of the display the
        # window actually opens on. pygame.display.Info() only reports display
        # 0, which on a multi-monitor setup leaves black bars on any other display.
        screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN, **display_kwargs)
    screen_w, screen_h = screen.get_size()
    print(f"Slideshow size: {screen_w}x{screen_h}")
    pygame.display.set_caption("Image/Video Slideshow")

    media_files = load_media(folder)
    if not media_files:
        print("No media files found in folder:", folder)
        return

    clock = pygame.time.Clock()
    idx = 0
    running = True

    while running:
        # If we've reached the end of the list, re-randomize and start over
        if idx >= len(media_files):
            print("Reached end of slideshow, re-randomizing...")
            media_files = load_media(folder)
            idx = 0
            
        path = media_files[idx]
        ext = os.path.splitext(path)[1].lower()

        if ext in ('.mp4', '.mov', '.avi'):
            try:
                clip = VideoFileClip(path)
            except Exception as e:
                print(f"Error loading video {path}: {e}")
                idx = (idx + 1) % len(media_files)
                continue

            running = play_video(screen, clip, slide_duration, hold_duration)
            clip.close()
        else:
            original = pygame.image.load(path).convert()
            img_w, img_h = original.get_size()
            img = None
            scaled_for = None  # screen size `img` was scaled for

            pan_x = 0
            pan_speed = 25
            pan_finished = False
            pan_end_time = None
            start_time = time.time()

            while True:
                for event in pygame.event.get():
                    if event.type == pygame.QUIT or (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
                        running = False
                        break
                if not running:
                    break

                # (Re)scale to fit screen height whenever the screen size
                # changes, e.g. when the window is resized.
                screen_w, screen_h = screen.get_size()
                if scaled_for != (screen_w, screen_h):
                    new_w = int(img_w * screen_h / img_h)
                    img = pygame.transform.smoothscale(original, (new_w, screen_h))
                    scaled_for = (screen_w, screen_h)
                    pan_needed = new_w > screen_w
                    max_pan = max(0, new_w - screen_w)
                    pan_x = min(pan_x, max_pan)

                if pan_needed and pan_x < max_pan:
                    pan_x += pan_speed * clock.get_time() / 1000.0
                    pan_x = min(pan_x, max_pan)  # Ensure we don't overshoot
                    
                    # Check if panning just finished
                    if pan_x >= max_pan and not pan_finished:
                        pan_finished = True
                        pan_end_time = time.time()
                elif not pan_needed:
                    pan_x = 0
                    if not pan_finished:
                        pan_finished = True
                        pan_end_time = time.time()

                screen.fill((0, 0, 0))
                screen.blit(img, (-int(pan_x), 0))
                pygame.display.flip()
                clock.tick(60)

                # Check if we should exit - either slide duration exceeded or hold time after panning finished
                current_time = time.time()
                if current_time - start_time > slide_duration + hold_duration:
                    break

        idx += 1  # Simple increment - will be reset to 0 when reaching end

    pygame.quit()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Image/video slideshow")
    parser.add_argument("folder", help="folder with images and videos")
    parser.add_argument("display", nargs="?", type=int,
                        help="display index to show on (default: the display under the mouse)")
    parser.add_argument("-w", "--windowed", action="store_true",
                        help="run in a resizable window instead of fullscreen")
    args = parser.parse_args()
    main(args.folder, display=args.display, windowed=args.windowed)