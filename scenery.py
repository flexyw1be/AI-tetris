"""Original low-resolution landscape, generated once per window."""
from functools import lru_cache
from math import sin, sqrt
from random import Random

import pygame

from config import HEIGHT, WIDTH


def gradient(canvas, stops):
    for (start, first), (end, last) in zip(stops, stops[1:]):
        for y in range(start, end):
            color = pygame.Color(first).lerp(last, (y - start) / (end - start))
            pygame.draw.line(canvas, color, (0, y), (319, y))


def ridge(canvas, rng, points, base, light, shade):
    # Break each slope into small crags with a sunlit face.
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        roughness = 0
        for x in range(x0, x1):
            roughness = max(-3, min(3, roughness + rng.choice([-1, 0, 0, 1])))
            y = int(y0 + (y1 - y0) * (x - x0) / (x1 - x0)) + roughness
            color = light if y1 > y0 else shade
            pygame.draw.line(canvas, base, (x, min(y, 178)), (x, 178))
            pygame.draw.line(canvas, color, (x, y), (x, y + rng.randrange(1, 6)))


def pine(canvas, x, y, height, color):
    pygame.draw.line(canvas, color, (x, y - height), (x, y))
    for level in range(3):
        tip = y - height + level * height // 5
        spread = max(1, (level + 2) * height // 18)
        bottom = tip + height * 2 // 5
        pygame.draw.polygon(canvas, color, [(x, tip), (x - spread, bottom), (x + spread, bottom)])


@lru_cache(maxsize=1)
def landscape():
    rng = Random(31)
    sky = pygame.Surface((320, 240))
    gradient(sky, [(0, "#100d30"), (56, "#39216e"), (94, "#994197"),
                   (130, "#fa7785"), (155, "#ffb56f"), (175, "#f68780"),
                   (176, "#ac4e90"), (212, "#472569"), (240, "#171435")])
    for _ in range(205):
        x, y = rng.randrange(320), rng.randrange(108)
        sky.set_at((x, y), rng.choice(["#8564aa", "#d894d5", "#ffcbaf"]))
    # Sunset glow and thin cloud bands.
    for y in range(45, 176):
        for x in range(153, 320):
            distance = ((x - 246) ** 2 + (y - 126) ** 2) ** 0.5
            if distance < 82:
                sky.set_at((x, y), sky.get_at((x, y)).lerp("#ff994e", (1 - distance / 82) ** 2))
    for offset in range(-29, 30):
        if offset in (3, 10, 11, 18, 19, 20, 26, 27, 28):
            continue
        radius = int(sqrt(29 ** 2 - offset ** 2))
        color = pygame.Color("#fffbd0").lerp("#ff9856", (offset + 29) / 58)
        pygame.draw.line(sky, color, (246 - radius, 126 + offset), (246 + radius, 126 + offset))
    for _ in range(28):
        x, y = rng.randrange(-18, 320), rng.randrange(77, 146)
        color = sky.get_at((max(0, x), y)).lerp("#ffb294", 0.39)
        for k in range(3):
            pygame.draw.rect(sky, color, (x + rng.randrange(15), y - k, rng.randrange(6, 32), 1))
    ridge(sky, rng, [(0, 123), (23, 139), (56, 109), (88, 144), (118, 126),
                     (164, 167), (201, 140), (216, 152), (234, 138), (260, 154),
                     (292, 125), (320, 141)], "#9a4289", "#d66792", "#b4518c")
    ridge(sky, rng, [(0, 128), (38, 156), (61, 143), (109, 170), (182, 180),
                     (221, 161), (252, 172), (306, 144), (320, 150)],
          "#553077", "#844289", "#6a367e")
    for x in range(320):
        y = int(182 - 21 * (abs(x - 160) / 160) ** 2 + 3 * sin(x / 16))
        pygame.draw.line(sky, "#311e59", (x, y), (x, 180))
        pine(sky, x, y, rng.randint(4, 12), "#311e59")
    for y in range(180, 240):
        for _ in range(14):
            x = rng.randrange(320)
            color = sky.get_at((x, y)).lerp("#fb8d95", rng.uniform(0.06, 0.35))
            pygame.draw.rect(sky, color, (x, y, rng.randrange(2, 20), 1))
        x = rng.randrange(221, 255)
        pygame.draw.rect(sky, "#ffad89" if y < 197 else "#c85b90", (x, y, rng.randrange(3, 22), 1))
    for side in (-1, 1):
        for i in range(125):
            x = i if side == -1 else 319 - i
            y = int(172 + i * 0.53 + sin(i / 10) * 3)
            pygame.draw.line(sky, "#21133f", (x, y), (x, 239))
        for i in range(122):
            x = i if side == -1 else 319 - i
            y = int(181 + i * 0.51 + sin(i / 10) * 3)
            pygame.draw.line(sky, "#100e29", (x, y), (x, 239))
            if rng.random() < 0.36:
                pine(sky, x, y, int((125 - i) * rng.uniform(.19, .56)), "#100e29")
    return pygame.transform.scale(sky, (WIDTH, HEIGHT))


def draw_sky(surface):
    surface.blit(landscape(), (0, 0))
    ticks = pygame.time.get_ticks() / 460
    for i, (x, y) in enumerate([(75, 96), (270, 58), (814, 113), (669, 48),
                                 (183, 270), (330, 238), (878, 246), (530, 87)]):
        size = 3 + int(2 * (1 + sin(ticks + i * 1.8)))
        pygame.draw.rect(surface, "#ffeaca", (x - size, y, size * 2 + 3, 3))
        pygame.draw.rect(surface, "#ffeaca", (x, y - size, 3, size * 2 + 3))
