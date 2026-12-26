import pygame

from config import AUDIO, FPS
from menu import Menu
from figure import Figure
from finish import Finish
from utility import check_break_lines
from ui import draw_game, overlay, quit_game
from ai import BASE, MODEL, choose_move, load_model
from engine import lost, mask


class Game:
    def __init__(self, display, model=None, gamma=None):
        self.display = display
        if model is not None or MODEL.exists():
            self.weights, self.gamma = load_model(model or MODEL)
        else:
            self.weights, self.gamma = BASE, 0.5
        if gamma is not None:
            self.gamma = gamma
        self.clock = pygame.time.Clock()
        self.m = Menu(display)
        while True:
            self.start_game()
            self.run()
            if self.game_over:
                draw_game(display, self)
                self.return_home = Finish(display, self.score).return_home
            if self.return_home:
                self.m = Menu(display)

    def start_game(self):
        if AUDIO:
            pygame.mixer.music.play(-1)
        self.colors = {}
        self.list_of_blocks = []
        self.game_over = self.return_home = False
        self.score = self.count_of_broken_lines = self.counter = 0
        self.count_of_figures = 1
        self.paused = self.pressing_down = False
        self.g = 1.75
        self.f = Figure(0, 0)
        self.next_figure = Figure(0, 0)
        if self.m.mode == 0:
            self.get_pos()

    def events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                quit_game()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    self.paused = not self.paused
                    if AUDIO:
                        if self.paused:
                            pygame.mixer.music.pause()
                        else:
                            pygame.mixer.music.unpause()
                elif event.key == pygame.K_ESCAPE and self.paused:
                    self.return_home = True
                    return
                elif self.m.mode == 1 and not self.paused:
                    if event.key == pygame.K_UP:
                        self.f.rotate_right(self.list_of_blocks)
                    elif event.key == pygame.K_DOWN:
                        self.pressing_down = True
                    elif event.key == pygame.K_LEFT:
                        self.f.move_x(-1, self.list_of_blocks)
                    elif event.key == pygame.K_RIGHT:
                        self.f.move_x(1, self.list_of_blocks)
            elif event.type == pygame.KEYUP and event.key == pygame.K_DOWN:
                self.pressing_down = False

    def run(self):
        auto = self.m.mode == 0
        while not self.game_over:
            self.events()
            if self.return_home:
                return
            draw_game(self.display, self)
            if self.paused:
                overlay(self.display, "ПАУЗА", self.score, "ПРОДОЛЖИТЬ", "ПРОБЕЛ")
            else:
                self.counter += 1
                interval = max(1, int(FPS // self.g))
                if auto or self.pressing_down or self.counter % interval == 0:
                    self.f.move_y(self.list_of_blocks)
                    if not self.f.life:
                        self.lock()
            pygame.display.flip()
            self.clock.tick(150 if auto else FPS)

    def lock(self):
        self.list_of_blocks.extend(self.f.cords)
        self.colors.update(dict.fromkeys(self.f.cords, self.f.type))
        self.list_of_blocks, self.g, self.score, self.count_of_broken_lines = check_break_lines(
            self.list_of_blocks, self.g, self.score, self.count_of_broken_lines, self.colors)
        self.game_over = lost(mask(self.list_of_blocks))
        if self.game_over:
            return
        self.f = self.next_figure
        self.next_figure = Figure(0, 0)
        self.count_of_figures += 1
        if self.m.mode == 0:
            self.get_pos()
        elif mask(self.f.cords) & mask(self.list_of_blocks):
            self.game_over = True

    def get_pos(self):
        move = choose_move(mask(self.list_of_blocks), self.f.type, self.weights,
                           self.next_figure.type, self.gamma)
        if move is None:
            self.game_over = True
            return
        self.f.rotation = move.rotation
        self.f.x = move.x
        self.f.update()
