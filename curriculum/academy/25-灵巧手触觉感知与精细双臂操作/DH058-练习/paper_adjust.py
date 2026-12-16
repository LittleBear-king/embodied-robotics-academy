from fractions import Fraction as F
from itertools import product
import json
import numpy as np


def require(condition, note):
    if not condition:
        raise RuntimeError(note)


def analytic(lo, hi, step, cap, gain_min, keep_sign):
    center = (F(lo) + hi) / 2
    radius = (F(hi) - lo) / 2
    worst = lambda u: radius + abs(u - center)
    allowed = []
    for j in range(-(cap // step), cap // step + 1):
        u = j * step
        if keep_sign:
            safe = (u == 0 or 0 < u <= lo or hi <= u < 0)
        else:
            safe = (u == 0 or 0 < u <= 2 * lo or 2 * hi <= u < 0)
        if safe:
            allowed.append((worst(u), abs(u), u))
    loss, _, u = min(allowed)
    improvement = worst(0) - loss
    selected = u if u and improvement >= gain_min else 0
    return selected, int(worst(selected)), len(allowed)


def grid_check(lo, hi, step, cap, gain_min, keep_sign):
    actions = np.arange(-(cap // step), cap // step + 1, dtype=np.int64) * step
    # Twice the paper units include all endpoints and extra half-mark witnesses.
    xs = np.arange(2 * lo, 2 * hi + 1, dtype=np.int64)
    diffs = xs[None, :] - 2 * actions[:, None]
    if keep_sign:
        safe = ((xs[None, :] * diffs >= 0)
                & ((xs[None, :] != 0) | (diffs == 0))
                & (np.abs(diffs) <= np.abs(xs[None, :]))).all(axis=1)
    else:
        safe = (np.abs(diffs) <= np.abs(xs[None, :])).all(axis=1)
    candidates = actions[safe]
    losses = np.abs(diffs[safe]).max(axis=1)
    order = np.lexsort((candidates, np.abs(candidates), losses))
    i = order[0]
    u = int(candidates[i])
    base = int(np.abs(xs).max())
    chosen = u if u and base - int(losses[i]) >= 2 * gain_min else 0
    return chosen, int(np.abs(xs - 2 * chosen).max()) // 2, len(candidates)


def main():
    compared = 0
    for lo, hi, step, cap, gain_min, keep_sign in product(
        range(-6, 7), range(-6, 7), (1, 2, 4), (0, 3, 8), (0, 1, 3), (False, True)
    ):
        if lo > hi:
            continue
        args = lo, hi, step, cap, gain_min, keep_sign
        require(analytic(*args) == grid_check(*args), f"cross-check mismatch {args}")
        compared += 1

    controls = (
        (analytic(-1, 3, 1, 5, 0, False) == (0, 3, 1), "cross-zero abstention"),
        (analytic(2, 5, 1, 3, 0, False) == (3, 2, 4), "robust budget winner"),
        (analytic(2, 5, 1, 3, 0, True) == (2, 3, 3), "direction preserving"),
        (analytic(1, 4, 1, 3, 0, False) == (2, 2, 3), "scaled guard"),
        (analytic(1, 2, 4, 8, 0, False) == (0, 2, 1), "grid can exclude all moves"),
        (analytic(1, 3, 1, 2, 3, False) == (0, 3, 3), "minimum gain can defer"),
        (analytic(1, 2, 1, 3, 0, False) == (1, 1, 3), "tie prefers smaller motion"),
        (analytic(-5, -2, 1, 3, 0, False) == (-3, 2, 4), "sign mirror"),
        (analytic(0, 0, 1, 8, 0, True) == (0, 0, 1), "zero is maintained"),
    )
    for ok, label in controls:
        require(ok, label)
    print(json.dumps({"cases": compared, "controls": len(controls),
                      "tracks": ["fraction_interval", "numpy_finite_grid"],
                      "scope": "fictional_marks"}, sort_keys=True))


if __name__ == "__main__":
    main()
