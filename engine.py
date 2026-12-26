"""Display-independent board. Bit 10*y+x represents cell (x, y)."""
from functools import lru_cache

FIGURES = [
    [[3, 4, 5, 6], [5, 15, 25, 35]],
    [[4, 5, 14, 15], [4, 5, 14, 15]],
    [[4, 5, 15, 16], [5, 15, 14, 24]],
    [[5, 6, 14, 15], [5, 15, 16, 26]],
    [[5, 14, 15, 16], [5, 15, 16, 25], [4, 5, 6, 15], [5, 14, 15, 25]],
    [[4, 5, 6, 16], [5, 15, 25, 24], [4, 14, 15, 16], [5, 6, 15, 25]],
    [[14, 4, 5, 6], [4, 5, 15, 25], [6, 14, 15, 16], [5, 15, 25, 26]]
]

POINTS = {0: 0, 1: 1000, 2: 2000, 3: 6000, 4: 24000}

# цвета
COLORS = [
    'DeepSkyBlue',
    'DarkViolet',
    'Salmon',
    'Cyan',
    'Yellow',
    'Crimson',
    'LimeGreen'
]


ROW = (1 << 10) - 1
BOTTOM = ROW << 190
LEFT_EDGE = sum(1 << i for i in range(0, 200, 10))
RIGHT_EDGE = LEFT_EDGE << 9


def mask(cells):
    result = 0
    for cell in cells:
        result |= 1 << cell
    return result


def indices(board):
    while board:
        bit = board & -board
        yield bit.bit_length() - 1
        board ^= bit


def lost(board):
    return bool(board & ROW)


def can_fall(board, piece):
    return not (piece & BOTTOM or board & (piece << 10))


def landing(board, piece):
    if board & piece:
        return None
    while can_fall(board, piece):
        piece <<= 10
    return piece


def clear_lines(board):
    # Intersect the ten columns at the first bit of each full row.
    pairs = board & (board >> 1)
    groups = pairs & (pairs >> 2)
    full = groups & (groups >> 4) & (pairs >> 8) & LEFT_EDGE
    count = full.bit_count()
    # Removing top rows first keeps the remaining row indices valid.
    for index in indices(full):
        above = board & ((1 << index) - 1)
        below = board >> (index + 10)
        board = (above | (below << index)) << 10
    return board, count


@lru_cache(maxsize=7)
def placements(kind):
    options = []
    seen = set()
    for rotation, shape in enumerate(FIGURES[kind]):
        columns = [cell % 10 for cell in shape]
        for x in range(-min(columns), 10 - max(columns)):
            piece = mask(cell + x for cell in shape)
            if piece not in seen:
                options.append((rotation, x, piece))
                seen.add(piece)
    return options
