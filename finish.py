import pygame

from ui import overlay, quit_game


class Finish:
    def __init__(self, display, score):
        if pygame.mixer.get_init():
            pygame.mixer.music.stop()
        overlay(display, "ИГРА ОКОНЧЕНА", score, "ЕЩЁ РАЗ", "ENTER")
        pygame.display.flip()
        self.return_home = False
        while True:
            event = pygame.event.wait()
            if event.type == pygame.QUIT:
                quit_game()
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_ESCAPE):
                    self.return_home = event.key == pygame.K_ESCAPE
                    return
