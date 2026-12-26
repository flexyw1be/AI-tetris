"""Headless simulation. No display, sound, sleeps or global random state."""
from functools import lru_cache
from pathlib import Path
from random import Random
from typing import NamedTuple

from ai import choose_move
from engine import FIGURES, POINTS, lost


class Result(NamedTuple):
    pieces: int
    lines: int
    score: int
    survived: bool


@lru_cache(maxsize=2)
def read_sequence(path):
    sequence = tuple(map(int, Path(path).read_text().split()))
    if not sequence or any(not 0 <= kind < len(FIGURES) for kind in sequence):
        raise ValueError("Expected piece IDs from 0 to 6")
    return sequence


@lru_cache(maxsize=64)
def sequence(seed, limit):
    rng = Random(seed)
    return tuple(rng.randrange(len(FIGURES)) for _ in range(limit))


def play(weights, pieces, gamma=0):
    board = lines = score = 0
    for index, kind in enumerate(pieces):
        next_kind = pieces[index + 1] if index + 1 < len(pieces) else None
        move = choose_move(board, kind, weights, next_kind, gamma)
        if move is None:
            return Result(index, lines, score, False)
        board = move.board
        lines += move.cleared
        score += POINTS[move.cleared]
        if lost(board):
            return Result(index + 1, lines, score, False)
    return Result(len(pieces), lines, score, True)


class Game:
    """Compatibility entry point for callers of Game(display, weights)."""
    def __init__(self, display, weights):
        result = play(weights, read_sequence("figures.txt"))
        self.count_of_broken_lines = result.lines
        self.count_of_figures = result.pieces
        self.score = result.score
