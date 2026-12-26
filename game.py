import pygame

from config import BACKGROUND_COLOR, FPS, GRID_COLOR, MENU_FONT, SCORES_FONT
from menu import Menu
from figure import Figure
from finish import Finish
from utility import check_break_lines, draw_grid, draw_blocks, draw_figure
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
            if self.return_home:
                self.m = Menu(display)
            else:
                Finish(display, self.score)

    def start_game(self):
        pygame.mixer.music.play(-1)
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
                pygame.quit()
                raise SystemExit
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    self.paused = not self.paused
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

    def draw_field(self) -> None:
        for y in range(20):
            for x in range(10):
                draw_grid(self.display, x, y)
                if y * 10 + x in self.f.cords:
                    draw_figure(self.display, x, y, self.f.color)
                if y * 10 + x in self.next_figure.cords:
                    draw_figure(self.display, x + 8, y + 2, self.next_figure.color)
                if y * 10 + x in self.list_of_blocks:
                    draw_blocks(self.display, x, y)

    def hud(self) -> None:
        self.scores_text = SCORES_FONT.render('score: ' + str(self.score), True, GRID_COLOR)
        self.figures_text = SCORES_FONT.render('figures: ' + str(self.count_of_figures), True, GRID_COLOR)
        self.lines_text = SCORES_FONT.render('lines: ' + str(self.count_of_broken_lines), True, GRID_COLOR)
        self.display.blit(self.scores_text, (20, 20))
        self.display.blit(self.figures_text, (20, 80))
        self.display.blit(self.lines_text, (20, 50))

    def run(self):
        auto = self.m.mode == 0
        while not self.game_over:
            self.events()
            if self.return_home:
                return
            self.display.fill(BACKGROUND_COLOR)
            self.hud()
            self.draw_field()
            if self.paused:
                self.display.blit(MENU_FONT.render("Pause", True, "black"), (300, 250))
                self.display.blit(SCORES_FONT.render("SPACE: resume   ESC: home", True, "black"), (210, 300))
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
        self.list_of_blocks, self.g, self.score, self.count_of_broken_lines = check_break_lines(
            self.list_of_blocks, self.g, self.score, self.count_of_broken_lines)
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
