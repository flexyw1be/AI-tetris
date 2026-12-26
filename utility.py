from engine import POINTS, ROW, clear_lines, indices, mask


def check_break_lines(lst, g, score, lines, colors=None):
    before = mask(lst)
    board, cleared = clear_lines(before)
    lines += cleared
    if cleared:
        g = 1.75 + lines // 30
        if colors is not None:
            # Remaining cells keep their relative order as whole rows fall.
            rows = {row for row in range(20) if ((before >> (row * 10)) & ROW) == ROW}
            remaining = [colors[i] for i in indices(before) if i // 10 not in rows]
            colors.clear()
            colors.update(zip(indices(board), remaining))
    return list(indices(board)), g, score + POINTS[cleared], lines
