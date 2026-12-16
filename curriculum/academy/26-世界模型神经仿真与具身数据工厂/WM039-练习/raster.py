"""Fictional paper rectangles on a tiny integer-symbol grid."""
from itertools import product

W, H = 3, 2
PALETTE = (0, 1, 2)


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def validate(rectangles, mode, background):
    need(type(mode) is int and mode in (0, 1), "invalid sample convention")
    need(type(background) is int and background in PALETTE, "invalid background")
    for xl, yt, xr, yb, label in rectangles:
        need(all(type(v) is int for v in (xl, yt, xr, yb)), "invalid coordinate")
        need(xl < xr and yt < yb, "empty or reversed rectangle")
        need(type(label) is int and label in PALETTE, "invalid rectangle symbol")


def by_point(rectangles, mode, background):
    validate(rectangles, mode, background)
    rows = []
    for j in range(H):
        row = []
        for i in range(W):
            color = background
            x, y = 2 * i + mode, 2 * j + mode
            for xl, yt, xr, yb, label in rectangles:
                if xl <= x < xr and yt <= y < yb:
                    color = label
            row.append(color)
        rows.append(tuple(row))
    return tuple(rows)


def ceil_half(a):
    return -((-a) // 2)


def by_runs(rectangles, mode, background):
    validate(rectangles, mode, background)
    grid = [[background] * W for _ in range(H)]
    for xl, yt, xr, yb, label in rectangles:
        lo = max(0, ceil_half(xl - mode))
        hi = min(W, ceil_half(xr - mode))
        top = max(0, ceil_half(yt - mode))
        bottom = min(H, ceil_half(yb - mode))
        if lo < hi and top < bottom:
            for j in range(top, bottom):
                grid[j][lo:hi] = [label] * (hi - lo)
    return tuple(map(tuple, grid))


def delta(a, b):
    return tuple((j, i) for j in range(H) for i in range(W) if a[j][i] != b[j][i])


def reject(rectangles, mode, background, reason):
    for fn in (by_point, by_runs):
        try:
            fn(rectangles, mode, background)
        except ValueError as exc:
            need(str(exc) == reason, "wrong error")
        else:
            raise RuntimeError("invalid raster parameters accepted")


def main():
    rect = ((1, 0, 3, 4, 1),)
    expected_half = ((1, 0, 0), (1, 0, 0))
    expected_integer = ((0, 1, 0), (0, 1, 0))
    cover = ((0, 0, 4, 4, 1), (2, 0, 6, 4, 2))
    for f in (by_point, by_runs):
        need(f(rect, 1, 0) == expected_half, "half-open half-pixel")
        need(f(rect, 0, 0) == expected_integer, "integer origin")
        need(delta(f(rect, 0, 0), f(rect, 1, 0)) ==
             ((0, 0), (0, 1), (1, 0), (1, 1)), "unexpected pixel delta")
        need(f(cover, 1, 0) != f(cover[::-1], 1, 0), "order lost")
        need(f(((-5, -4, -1, 4, 1),), 1, 2) == ((2, 2, 2), (2, 2, 2)),
             "out-of-grid rectangle")
        need(f(((-1, -1, 2, 2, 1),), 1, 0) == f(((0, 0, 2, 2, 1),), 1, 0),
             "expected collision of geometry under sampling")
    reject(rect, True, 0, "invalid sample convention")
    reject(rect, 1, 9, "invalid background")
    reject(((False, 0, 1, 2, 0),), 1, 0, "invalid coordinate")
    reject(((1, 0, 1, 2, 0),), 1, 0, "empty or reversed rectangle")
    reject(((0, 0, 2, 2, 7),), 1, 0, "invalid rectangle symbol")
    edges_x = [(-3, 1), (-1, 4), (0, 2), (1, 3), (2, 6), (3, 8), (7, 9)]
    edges_y = [(-3, 1), (0, 2), (1, 3), (2, 4), (3, 6), (5, 7)]
    choices = [
        (xl, yt, xr, yb, label)
        for (xl, xr), (yt, yb), label in product(edges_x, edges_y, (1, 2))
    ]
    total = 0
    for a, b, mode, background in product(choices, choices, (0, 1), (0, 2)):
        need(by_point((a, b), mode, background) == by_runs((a, b), mode, background),
             "independent implementations disagree")
        total += 1
    print("finite_cases", total)
    print("format_negatives", 5)
    print("worked_checks", 6)
    print("coordinate_convention_delta", len(delta(expected_integer, expected_half)))


if __name__ == "__main__":
    main()
