"""Pixel-art widgets shared by the menu, playfield and results."""
from functools import lru_cache

import pygame

from config import WIDTH
from engine import indices, landing, mask
from lettering import logo, text
from scenery import draw_sky

INK = "#180f35"
PANEL = "#251949"
MUTED = "#c9b8ee"
TEAL = "#65f6dc"
GOLD = "#ffca62"
COLORS = ("#43dbfa", "#ffcb4b", "#ff5f8c", "#62e891", "#b687ff", "#ff844d", "#548bff")
BOARD = pygame.Rect(330, 60, 300, 600)


def box(surface, rect, color, corner=6):
    rect = pygame.Rect(rect)
    surface.fill(color, rect.inflate(-corner * 2, 0))
    surface.fill(color, rect.inflate(0, -corner * 2))


def panel(surface, rect, color=PANEL, border="#9673cd"):
    rect = pygame.Rect(rect)
    box(surface, rect.move(0, 5), INK, 9)
    box(surface, rect, INK, 9)
    box(surface, rect.inflate(-6, -6), border, 9)
    box(surface, rect.inflate(-12, -12), color, 9)


def button(surface, rect, title, active):
    face = GOLD if active else "#392664"
    border = "#fff0a6" if active else "#9976d1"
    panel(surface, rect, face, border)
    surface.fill("#ec8139" if active else "#27194d",
                 (rect.left + 11, rect.bottom - 11, rect.width - 22, 5))
    text(surface, title, rect.centerx, rect.centery - 2, 3,
         INK if active else "#fff2e7", rect.width - 40)
    if active:
        offset = (pygame.time.get_ticks() // 300 % 2) * 4
        for direction in (-1, 1):
            x = rect.centerx + direction * (rect.width // 2 + 14 + offset)
            for i in range(4):
                surface.fill(INK, (x + direction * i * 5 - 3, rect.centery - 5 * i - 5, 11, 10 * i + 11))
            for i in range(4):
                surface.fill(GOLD, (x + direction * i * 5, rect.centery - 5 * i - 2, 5, 10 * i + 5))


def hint(surface, key, description, x, y):
    width = 12 * len(key) + 18
    box(surface, (x, y - 14, width, 28), "#513873", 4)
    text(surface, key, x + width // 2, y)
    image_width = len(description) * 12 - 2
    text(surface, description, x + width + 10 + image_width // 2, y, 2, MUTED)


@lru_cache(maxsize=32)
def tile(kind, size, ghost=False):
    image = pygame.Surface((size, size), pygame.SRCALPHA)
    face = pygame.Color(COLORS[kind])
    rect = image.get_rect().inflate(-2, -2)
    if ghost:
        pygame.draw.rect(image, (*face[:3], 40), rect)
        pygame.draw.rect(image, (*face[:3], 175), rect, 2)
        return image
    box(image, rect, face.lerp(INK, 0.45), 3)
    box(image, rect.inflate(0, -4).move(0, -2), face, 3)
    image.fill(face.lerp("white", 0.55), (4, 1, size - 8, 3))
    image.fill(face.lerp("white", 0.3), (1, 4, 3, size - 11))
    image.fill(face.lerp(INK, 0.12), (size - 5, 4, 4, size - 11))
    return image


def preview(surface, figure, x, y):
    cells = [(cell % 10, cell // 10) for cell in figure.cords]
    xs, ys = zip(*cells)
    origin_x = x - (min(xs) + max(xs) + 1) * 13
    origin_y = y - (min(ys) + max(ys) + 1) * 13
    for col, row in cells:
        surface.blit(tile(figure.type, 26), (origin_x + col * 26, origin_y + row * 26))


@lru_cache(maxsize=1)
def field_background():
    field = pygame.Surface(BOARD.size)
    field.fill("#110e28")
    for x in range(0, BOARD.w, 30):
        for y in range(0, BOARD.h, 30):
            pygame.draw.rect(field, "#20193c", (x, y, 30, 30), 1)
    return field


def draw_board(surface, board, colors, figure):
    panel(surface, BOARD.inflate(22, 22), "#342255", "#c597f5")
    surface.blit(field_background(), BOARD)

    def put(cell, kind, ghost=False):
        pos = BOARD.x + cell % 10 * 30, BOARD.y + cell // 10 * 30
        surface.blit(tile(kind, 30, ghost), pos)

    for cell in board:
        put(cell, colors[cell])
    if figure:
        shadow = landing(mask(board), mask(figure.cords))
        if shadow:
            for cell in indices(shadow):
                put(cell, figure.type, True)
        for cell in figure.cords:
            put(cell, figure.type)


def draw_game(surface, game):
    draw_sky(surface)
    draw_board(surface, game.list_of_blocks, game.colors, None if game.game_over else game.f)
    auto = game.m.mode == 0
    surface.blit(logo(4), (50, 80))
    panel(surface, (56, 160, 228, 264))
    text(surface, "СЧЁТ", 170, 197, 2, MUTED)
    text(surface, str(game.score), 170, 237, 5, GOLD, 196)
    surface.fill("#523970", (80, 274, 180, 2))
    text(surface, "ЛИНИИ", 170, 304, 2, MUTED)
    text(surface, str(game.count_of_broken_lines), 170, 339, 4, TEAL, 196)
    text(surface, "ФИГУРЫ", 124, 391, 2, MUTED)
    text(surface, str(game.count_of_figures), 225, 391, 2, width=88)

    panel(surface, (676, 77, 228, 193))
    text(surface, "ДАЛЬШЕ", 790, 112, 2, MUTED)
    preview(surface, game.next_figure, 790, 190)
    panel(surface, (676, 291, 228, 133))
    text(surface, "УРОВЕНЬ", 790, 323, 2, MUTED)
    text(surface, str(1 + game.count_of_broken_lines // 30), 790, 360, 4, GOLD, 190)
    surface.fill(INK, (700, 392, 180, 10))
    surface.fill(TEAL, (700, 392, game.count_of_broken_lines % 30 * 6, 10))
    panel(surface, (56, 447, 228, 68))
    text(surface, "ИГРАЕТ ИИ" if auto else "ИГРОК", 170, 481, 3, TEAL)
    if not auto:
        panel(surface, (676, 447, 228, 150))
        hint(surface, "←→", "ДВИЖЕНИЕ", 698, 481)
        hint(surface, "↑", "ПОВОРОТ", 698, 522)
        hint(surface, "↓", "УСКОРЕНИЕ", 698, 563)
    hint(surface, "ПРОБЕЛ", "ПАУЗА", 80, 638)


def overlay(surface, heading, score, action, key):
    veil = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
    veil.fill((9, 6, 31, 180))
    surface.blit(veil, (0, 0))
    panel(surface, (245, 204, 470, 312), border="#c597f5")
    text(surface, heading, WIDTH // 2, 265, 5, GOLD)
    text(surface, "СЧЁТ  " + str(score), WIDTH // 2, 328, 3, TEAL, 400)
    hint(surface, key, action, WIDTH // 2 - 13 - 6 * (len(key) + len(action)), 401)
    hint(surface, "ESC", "В МЕНЮ", WIDTH // 2 - 67, 455)


def quit_game():
    pygame.quit()
    raise SystemExit
