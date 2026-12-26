"""Small bitmap alphabet. Each integer encodes one five-pixel row."""
from functools import lru_cache

import pygame

GLYPHS = {
    "А": (14, 17, 17, 31, 17, 17, 17), "Б": (31, 16, 16, 30, 17, 17, 30),
    "В": (30, 17, 17, 30, 17, 17, 30), "Г": (31, 16, 16, 16, 16, 16, 16),
    "Д": (6, 10, 10, 10, 10, 31, 17), "Е": (31, 16, 16, 30, 16, 16, 31),
    "Ё": (10, 0, 31, 16, 30, 16, 31), "Ж": (21, 21, 21, 14, 21, 21, 21),
    "З": (14, 17, 1, 6, 1, 17, 14), "И": (17, 17, 19, 21, 25, 17, 17),
    "Й": (10, 4, 17, 19, 21, 25, 17), "К": (17, 18, 20, 24, 20, 18, 17),
    "Л": (7, 9, 9, 9, 9, 9, 17), "М": (17, 27, 21, 21, 17, 17, 17),
    "Н": (17, 17, 17, 31, 17, 17, 17), "О": (14, 17, 17, 17, 17, 17, 14),
    "П": (31, 17, 17, 17, 17, 17, 17), "Р": (30, 17, 17, 30, 16, 16, 16),
    "С": (14, 17, 16, 16, 16, 17, 14), "Т": (31, 4, 4, 4, 4, 4, 4),
    "У": (17, 17, 17, 15, 1, 17, 14), "Ф": (4, 14, 21, 21, 14, 4, 4),
    "Х": (17, 17, 10, 4, 10, 17, 17), "Ц": (18, 18, 18, 18, 18, 31, 1),
    "Ч": (17, 17, 17, 15, 1, 1, 1), "Ш": (21, 21, 21, 21, 21, 21, 31),
    "Щ": (21, 21, 21, 21, 21, 31, 1), "Ы": (17, 17, 17, 29, 21, 21, 29),
    "Ь": (16, 16, 16, 30, 17, 17, 30), "Э": (14, 17, 1, 7, 1, 17, 14),
    "Ю": (18, 21, 21, 29, 21, 21, 18), "Я": (15, 17, 17, 15, 5, 9, 17),
    "0": (14, 17, 17, 17, 17, 17, 14), "1": (4, 12, 4, 4, 4, 4, 14),
    "2": (14, 17, 1, 2, 4, 8, 31), "3": (30, 1, 1, 14, 1, 1, 30),
    "4": (2, 6, 10, 18, 31, 2, 2), "5": (31, 16, 16, 30, 1, 1, 30),
    "6": (14, 16, 16, 30, 17, 17, 14), "7": (31, 1, 2, 4, 8, 8, 8),
    "8": (14, 17, 17, 14, 17, 17, 14), "9": (14, 17, 17, 15, 1, 1, 14),
    "N": (17, 25, 25, 21, 19, 19, 17), "S": (15, 16, 16, 14, 1, 1, 30),
    "R": (30, 17, 17, 30, 20, 18, 17), "I": (14, 4, 4, 4, 4, 4, 14),
    ".": (0, 0, 0, 0, 0, 6, 6), " ": (0,) * 7,
    "←": (0, 4, 8, 31, 8, 4, 0), "→": (0, 4, 2, 31, 2, 4, 0),
    "↑": (4, 14, 21, 4, 4, 4, 4), "↓": (4, 4, 4, 4, 21, 14, 4),
}
for latin, cyrillic in zip("AECTP", "АЕСТР"):
    GLYPHS[latin] = GLYPHS[cyrillic]


@lru_cache(maxsize=256)
def label(value, size, color):
    image = pygame.Surface(((len(value) * 6 - 1) * size, size * 7), pygame.SRCALPHA)
    for index, character in enumerate(value):
        for row, bits in enumerate(GLYPHS[character]):
            for x in range(5):
                if bits & (16 >> x):
                    image.fill(color, ((index * 6 + x) * size, row * size, size, size))
    return image


def text(surface, value, x, y, size=2, color="#fff4e8", width=None):
    if width:
        size = min(size, max(1, width // (len(value) * 6 - 1)))
    image = label(value, size, color)
    surface.blit(image, image.get_rect(center=(x, y)))


@lru_cache(maxsize=2)
def logo(scale):
    # Thick display letters with a stepped outline and a two-tone extrusion.
    letters = {
        "A": (30, 63, 51, 51, 63, 63, 51, 51),
        "I": (63, 63, 12, 12, 12, 12, 63, 63),
        "T": (63, 63, 12, 12, 12, 12, 12, 12),
        "E": (63, 63, 48, 62, 62, 48, 63, 63),
        "R": (62, 63, 51, 63, 62, 54, 51, 51),
        "S": (31, 63, 48, 62, 31, 3, 63, 62),
    }
    image = pygame.Surface((60 * scale, 12 * scale), pygame.SRCALPHA)
    pixels = []
    for index, character in enumerate("AITETRIS"):
        start = 1 + index * 7 + (3 if index >= 2 else 0)
        for row, bits in enumerate(letters[character]):
            for column in range(6):
                if bits & (32 >> column):
                    pixels.append((index, row, (start + column) * scale, (row + 1) * scale))
    for _, _, x, y in pixels:
        image.fill("#1a1039", (x - scale, y - scale, scale * 3, scale * 5))
    for index, row, x, y in pixels:
        if index < 2:
            top, bottom, shadow = "#b5fff6", "#37dcd9", "#1472a7"
        else:
            top, bottom, shadow = "#fff8d5", "#ffae49", "#da4754"
        image.fill(shadow, (x, y + scale, scale, scale * 2))
        image.fill(pygame.Color(top).lerp(bottom, row / 7), (x, y, scale, scale))
    return image
