import argparse

import pygame

from config import BACKGROUND_COLOR, HEIGHT, ICON, WIDTH
from game import Game


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", help="Path to best.json")
    parser.add_argument("--gamma", type=float, help="Weight of the next move (0 to 1)")
    args = parser.parse_args()
    if args.gamma is not None and not 0 <= args.gamma <= 1:
        parser.error("--gamma must be between 0 and 1")

    display = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption('AI-Tetris')
    pygame.display.set_icon(ICON)
    display.fill(BACKGROUND_COLOR)
    Game(display, args.model, args.gamma)
