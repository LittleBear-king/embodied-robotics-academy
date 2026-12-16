from fractions import Fraction as F
from itertools import product
import json
import numpy as np


def require(ok, note):
    if not ok:
        raise RuntimeError(note)


def recurrence(seq, initial, rho):
    z = initial
    out = [z]
    for x in seq:
        z = rho * z + (1 - rho) * x
        out.append(z)
    return out


def convolution(seq, initial, rho):
    n = len(seq)
    r = np.arange(n + 1)[:, None]
    j = np.arange(1, n + 1)[None, :]
    powers = np.power(rho, np.maximum(r - j, 0))
    weights = np.where(j <= r, (1 - rho) * powers, 0.0)
    return weights @ np.array(seq, dtype=float) + np.power(rho, r[:, 0]) * initial


def signed_integral(xs, ys):
    return sum(((b - a) * (u + v) / 2
                for a, b, u, v in zip(xs, xs[1:], ys, ys[1:])), F(0))


def direction(seq, initial, eta):
    last, d = initial, 0
    out = [F(initial)]
    for x in seq:
        if x != last:
            d = 1 if x > last else -1
        out.append(x + eta * d)
        last = x
    return out


def main():
    cases = 0
    for seq, z0, rho in product(
        product((-2, 0, 2), repeat=4), (-2, 0, 2), (F(1, 4), F(1, 2), F(3, 4))
    ):
        exact = recurrence(seq, F(z0), rho)
        numeric = convolution(seq, z0, float(rho))
        require(np.allclose(numeric, [float(z) for z in exact], rtol=0, atol=1e-12),
                f"cross-computation mismatch: {seq}, {z0}, {rho}")
        require(all(min(z0, *seq) <= z <= max(z0, *seq) for z in exact),
                "convex interval invariant")
        cases += 1

    rho = F(1, 2)
    triangle = (1, 2, 1, 0)
    path = recurrence(triangle, F(0), rho)
    closed = recurrence(triangle, F(3, 5), rho)
    hold = recurrence((1, 2, 2, 2), F(0), rho)
    static = direction((1, 2, 2, 2), 0, F(1, 4))
    controls = (
        (path == [F(0), F(1, 2), F(5, 4), F(9, 8), F(9, 16)], "hand triangle"),
        (path[3] - path[1] == F(5, 8), "paired branch contrast"),
        (hold[-2:] == [F(13, 8), F(29, 16)], "hold still evolving"),
        (static[-3:] == [F(9, 4)] * 3, "direction model holds constant"),
        (signed_integral((0, *triangle), path) == -F(29, 32), "open oriented polygon integral"),
        (closed[-1] == closed[0] and signed_integral((0, *triangle), closed) == -F(2, 5),
         "periodic initial condition and integral"),
        (recurrence((2,), F(0), F(1, 4))[-1] == recurrence((2, 2), F(0), rho)[-1],
         "equivalent hold refinement"),
        (recurrence((2, 2), F(0), F(1, 4))[-1] != F(3, 2), "mutated refinement"),
        (recurrence((2, 2, 2), F(2), rho) == [F(2)] * 4, "no excitation cannot identify rho"),
        ((hold[-1] - hold[-2]) / (hold[-2] - hold[-3]) == rho,
         "difference-ratio witness"),
    )
    for ok, label in controls:
        require(ok, label)
    print(json.dumps({"cases": cases, "controls": len(controls),
                      "tracks": ["exact_recurrence", "numpy_convolution"],
                      "evidence": "fictional_cards"}, sort_keys=True))


if __name__ == "__main__":
    main()
