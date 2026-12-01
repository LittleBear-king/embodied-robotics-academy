"""Paper hypothesis challenge. No motor design, hidden measurement, device or real data."""
from fractions import Fraction as F

TRAIN = (1, 3, 4)
HOLDOUT = (5, 6, 7)


def observed(x):
    # Separate synthetic formulas, observable only; not a physical loss.
    return 20 + F(x*x, 8), 13 + F((x+4)**2, 8)


def diff(points):
    a_b = map(observed, points)
    return dict(zip(points, (b-a for a, b in a_b), strict=True))


def known_rows(rows, limit):
    if not rows or limit is None:
        return "UNKNOWN", ()
    violations = tuple(x for x, d in rows.items() if d is not None and d > limit)
    if violations:
        return "COUNTEREXAMPLE", violations
    if any(v is None for v in rows.values()):
        return "UNKNOWN", ()
    return "NO_COUNTEREXAMPLE_IN_ROWS", ()


def verify():
    assert set(TRAIN).isdisjoint(HOLDOUT)
    train, held = diff(TRAIN), diff(HOLDOUT)
    # Independent expansion cancellation yields x - 5 across both blocks.
    for x in TRAIN + HOLDOUT:
        assert (train | held)[x] == x-5
    assert known_rows(train, 0) == ("NO_COUNTEREXAMPLE_IN_ROWS", ())
    assert known_rows(held, 0) == ("COUNTEREXAMPLE", (6, 7))
    # Either latent world has the exact same allowed observable and lacks a recorded hidden channel.
    latent = ((observed(7), -2), (observed(7), 2))
    assert latent[0][0] == latent[1][0] and latent[0][1] != latent[1][1]
    assert known_rows({x: None for x in HOLDOUT}, 0) == ("UNKNOWN", ())
    assert known_rows({5: None, 6: F(1), 7: None}, 0) == ("COUNTEREXAMPLE", (6,))
    print("PASS: preregistered finite challenge, held-out counterexamples 6/7, independent expansion, hidden unknown")
    print("Synthetic design question only; no true thermal values, measurements, ratings or operation.")


if __name__ == "__main__":
    verify()
