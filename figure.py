from random import randrange

from engine import COLORS, FIGURES, can_fall, mask


class Figure:
    def __init__(self, x, y, type=None):
        self.x, self.y = x, y
        self.type = randrange(len(FIGURES)) if type is None else type
        if not 0 <= self.type < len(FIGURES):
            raise ValueError("Invalid piece type")
        self.color = COLORS[self.type]
        self.rotation = randrange(len(FIGURES[self.type]))
        self.life = True
        self.update()

    def update(self):
        shape = FIGURES[self.type][self.rotation]
        self.cords = [cell + 10 * self.y + self.x for cell in shape]

    def move_y(self, blocks):
        if can_fall(mask(blocks), mask(self.cords)):
            self.y += 1
            self.update()
        else:
            self.life = False

    def _try_position(self, x, rotation, blocks):
        shape = FIGURES[self.type][rotation]
        if any(not 0 <= cell % 10 + x < 10 for cell in shape):
            return
        cells = [cell + 10 * self.y + x for cell in shape]
        if any(cell >= 200 or cell in blocks for cell in cells):
            return
        self.x, self.rotation, self.cords = x, rotation, cells

    def rotate_right(self, blocks):
        rotation = (self.rotation + 1) % len(FIGURES[self.type])
        self._try_position(self.x, rotation, blocks)

    def move_x(self, x, blocks):
        self._try_position(self.x + x, self.rotation, blocks)

    def __str__(self):
        return str(self.cords)
