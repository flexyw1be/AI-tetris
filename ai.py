"""Deterministic move search shared by the UI and the trainer."""
import json
import math
from functools import lru_cache
from pathlib import Path
from typing import NamedTuple

from engine import BOTTOM, LEFT_EDGE, RIGHT_EDGE, clear_lines, indices, landing, lost, mask, placements

BASE = (-63, 368, -538, -815, 684, 758, 783)
DEFAULT = BASE + (-65, -280)
EXTENDED = DEFAULT + (-90, -15, -20, -35, -12, -12)
MODEL = Path("checkpoints/best.json")


class Move(NamedTuple):
    rotation: int
    x: int
    piece: int
    board: int
    cleared: int
    score: float


def get_weights():
    return list(BASE)


def load_model(path=MODEL):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    weights = tuple(float(w) for w in data["weights"])
    gamma = float(data.get("gamma", 0))
    if len(weights) not in (7, 9, 15) or not all(map(math.isfinite, weights)):
        raise ValueError("Expected 7, 9 or 15 finite weights")
    if not 0 <= gamma <= 1:
        raise ValueError("gamma must be in [0, 1]")
    return weights, gamma


@lru_cache(maxsize=4096)
def geometry(piece):
    height = sum(20 - cell // 10 for cell in indices(piece))
    neighbors = ((piece & ~LEFT_EDGE) >> 1) | ((piece & ~RIGHT_EDGE) << 1)
    neighbors |= (piece << 10) | (piece >> 10)
    walls = (piece & (LEFT_EDGE | RIGHT_EDGE)).bit_count()
    floor = (piece & BOTTOM).bit_count()
    return height, neighbors, walls, floor


def field_features(board, extended):
    heights = []
    depth = 0
    for x in range(10):
        column = board & (LEFT_EDGE << x)
        height = 0
        if column:
            top = (column & -column).bit_length() - 1
            height = 20 - top // 10
        heights.append(height)
        if extended:
            # Each occupied cell contributes once per unfilled cell below it.
            blocks_below = 0
            while column:
                depth += 19 - (column.bit_length() - 1) // 10 - blocks_below
                column ^= 1 << (column.bit_length() - 1)
                blocks_below += 1
    bumpiness = sum(abs(a - b) for a, b in zip(heights, heights[1:]))
    holes = sum(heights) - board.bit_count()
    if not extended:
        return bumpiness, holes
    sides = [20, *heights, 20]
    wells = sum(max(0, min(sides[x], sides[x + 2]) - h)
                for x, h in enumerate(heights))
    horizontal = ((board ^ (board >> 1)) & ~RIGHT_EDGE).bit_count()
    vertical = ((board ^ (board >> 10)) & ~BOTTOM).bit_count()
    return bumpiness, holes, max(heights), sum(heights), depth, wells, horizontal, vertical


def evaluate(board, piece, after, cleared, weights):
    height, neighbors, walls, floor = geometry(piece)
    occupied = board | piece
    gaps = piece & ~BOTTOM & ~(occupied >> 10)
    deep = gaps & ~(BOTTOM >> 10) & ~(occupied >> 20)
    # Archived weights used two units per completed row.
    value = (weights[0] * height + weights[1] * 2 * cleared
             + weights[2] * gaps.bit_count() + weights[3] * deep.bit_count()
             + weights[4] * (neighbors & board).bit_count()
             + weights[5] * walls + weights[6] * floor)
    if len(weights) > 7:
        features = field_features(after, len(weights) == 15)
        value += sum(w * f for w, f in zip(weights[7:], features))
    return value


def get_score(lst, cords, y, weights):
    piece = mask(cell + y * 10 for cell in cords)
    occupied = mask(lst) | piece
    after, cleared = clear_lines(occupied)
    return evaluate(occupied ^ piece, piece, after, cleared, weights)


def choose_move(board, kind, weights=DEFAULT, next_kind=None, gamma=0):
    best = None
    for rotation, x, spawn in placements(kind):
        piece = landing(board, spawn)
        if piece is None:
            continue
        after, cleared = clear_lines(board | piece)
        value = evaluate(board, piece, after, cleared, weights)
        if lost(after):
            value = -math.inf
        elif gamma and next_kind is not None:
            future = choose_move(after, next_kind, weights)
            value = value + gamma * future.score if future else -math.inf
        if best is None or value > best.score:
            best = Move(rotation, x, piece, after, cleared, value)
    return best
