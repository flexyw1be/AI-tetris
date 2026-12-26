import pygame

from config import SWITCH_SOUND, WIDTH
from lettering import logo
from scenery import draw_sky
from ui import INK, box, button, hint, quit_game


class Menu:
    labels = ("СМОТРЕТЬ ИИ", "ИГРАТЬ", "ВЫХОД")
    buttons = [pygame.Rect(309, y, 342, 68) for y in (301, 385, 469)]

    def __init__(self, display):
        self.display = display
        self.selected = 0
        self.mode = self.show()

    def select(self, index):
        if index != self.selected:
            self.selected = index
            if SWITCH_SOUND:
                SWITCH_SOUND.play()

    def draw(self):
        draw_sky(self.display)
        title = logo(11)
        self.display.blit(title, title.get_rect(center=(WIDTH // 2, 169)))
        for i, rect in enumerate(self.buttons):
            button(self.display, rect, self.labels[i], i == self.selected)
        box(self.display, (287, 628, 386, 54), INK, 8)
        hint(self.display, "↑↓", "МЕНЮ", 315, 655)
        hint(self.display, "ENTER", "ВЫБРАТЬ", 470, 655)

    def show(self):
        clock = pygame.time.Clock()
        while True:
            self.draw()
            pygame.display.flip()
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    quit_game()
                if event.type == pygame.KEYDOWN:
                    if event.key in (pygame.K_UP, pygame.K_DOWN):
                        step = 1 if event.key == pygame.K_DOWN else -1
                        self.select((self.selected + step) % len(self.labels))
                    elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                        if self.selected == 2:
                            quit_game()
                        return self.selected
                if event.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN):
                    for i, rect in enumerate(self.buttons):
                        if rect.collidepoint(event.pos):
                            self.select(i)
                            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                                if i == 2:
                                    quit_game()
                                return i
            clock.tick(30)
