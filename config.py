from pathlib import Path

import pygame

pygame.init()

WIDTH, HEIGHT = 960, 720
FPS = 30
DATA = Path(__file__).parent / "data"

# Graphics and input also work on machines without a sound device.
SWITCH_SOUND = None
AUDIO = bool(pygame.mixer.get_init() and (DATA / "20.mp3").is_file())
if AUDIO:
    pygame.mixer.music.load(str(DATA / "20.mp3"))
    SWITCH_SOUND = pygame.mixer.Sound(str(DATA / "menu_switch.mp3"))
