import json
import random
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ai import BASE, DEFAULT, choose_move, field_features, load_model
from engine import BOTTOM, ROW, clear_lines, indices, landing, lost, mask
from figure import Figure
from fitness_game import play, read_sequence, sequence
from genetic_algorithm import parse_args, train
from utility import check_break_lines


class PhysicsTests(unittest.TestCase):
    def test_explicit_types_and_loss_boundary(self):
        for kind in range(7):
            self.assertEqual(Figure(0, 0, kind).type, kind)
        self.assertTrue(lost(mask([9])))
        self.assertFalse(lost(mask([10])))

    def test_overhang_blocks_lower_tip(self):
        board = mask([182, 183, 192])
        self.assertEqual(landing(board, mask([4, 14, 24, 23])), mask([154, 164, 174, 173]))

    def test_clear_rows(self):
        self.assertEqual(clear_lines(BOTTOM | (ROW << 170) | mask([150, 182])), (mask([170, 192]), 2))
        self.assertEqual(clear_lines(ROW | BOTTOM), (0, 2))
        self.assertEqual(clear_lines(mask(range(2, 12)))[1], 0)

    def test_colors_follow_blocks_after_two_clears(self):
        blocks = [150, 182, *range(170, 180), *range(190, 200)]
        colors = dict.fromkeys(blocks, 3)
        colors[150] = 0
        colors[182] = 6
        remaining, _, score, lines = check_break_lines(blocks, 1.75, 0, 0, colors)
        self.assertEqual(remaining, [170, 192])
        self.assertEqual(colors, {170: 0, 192: 6})
        self.assertEqual((score, lines), (2000, 2))

    def test_board_features(self):
        board = mask([170, 190, 191])
        self.assertEqual(field_features(board, False), (3, 1))
        self.assertEqual(field_features(board, True)[:5], (3, 1, 3, 4, 1))

    def test_predictions_match_animation_for_5000_pieces(self):
        board = 0
        for kind in sequence(777, 5000):
            move = choose_move(board, kind, BASE)
            if move is None:
                board = 0
                move = choose_move(board, kind, BASE)
            figure = Figure(0, 0, kind)
            figure.rotation, figure.x = move.rotation, move.x
            figure.update()
            blocks = list(indices(board))
            while figure.life:
                figure.move_y(blocks)
            self.assertEqual(mask(figure.cords), move.piece)
            board = 0 if lost(move.board) else move.board

    def test_next_move_uses_cleared_board(self):
        board = mask(range(194, 200))
        with patch("ai.choose_move", wraps=choose_move) as search:
            best = choose_move(board, 0, DEFAULT, 1, 0.5)
            self.assertIn(0, [call.args[0] for call in search.call_args_list])
            self.assertEqual(best.cleared, 1)
        self.assertEqual(choose_move(board, 0, DEFAULT, 1, 0), choose_move(board, 0, DEFAULT))

    def test_manual_rotation_and_wall(self):
        figure = Figure(0, 19, 0)
        figure.rotation = 0
        figure.update()
        figure.rotate_right([])
        self.assertEqual(figure.rotation, 0)
        figure.move_x(-4, [])
        self.assertEqual(figure.x, 0)


class TrainingTests(unittest.TestCase):
    def test_same_input_replays(self):
        pieces = read_sequence("figures.txt")[:50]
        random.seed(123)
        first = play(BASE, pieces)
        random.seed(456)
        self.assertEqual(first, play(BASE, pieces))
        self.assertEqual(play(BASE, [0]).pieces, 1)

    def test_resume_and_model_loading(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            settings = ["--population", "4", "--games", "2", "--validation", "1",
                        "--generations", "2", "--limit", "12", "--features", "15",
                        "--figures", "figures.txt", "--elite", "1"]
            full = train(parse_args(settings + ["--output", str(path / "full")]))
            args = settings + ["--output", temp]
            with patch("genetic_algorithm.offspring", side_effect=KeyboardInterrupt):
                with self.assertRaises(KeyboardInterrupt):
                    train(parse_args(args))
            state = train(parse_args(args + ["--resume", "--workers", "2"]))
            self.assertEqual(state, full)
            self.assertEqual(state, json.loads((path / "state.json").read_text()))
            self.assertEqual(load_model(path / "best.json"), (tuple(full["best"]["weights"]), 0))
            with self.assertRaises(ValueError):
                train(parse_args(args + ["--resume", "--seed", "100"]))


if __name__ == "__main__":
    unittest.main()
