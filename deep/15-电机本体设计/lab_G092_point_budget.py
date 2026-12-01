"""Synthetic signed work points for a body-side requirement report. Never real motor selection."""
from fractions import Fraction as F

R = F(4)
FORWARD, BACK = F(3, 4), F(1, 2)


def map_point(t, w, ratio, forwards, backwards):
    if None in (t, w, ratio):
        return None
    if ratio <= 0:
        raise ValueError("paper ratio must be positive")
    po = t * w
    if not po:
        return None  # Holds and zero-load require separate models in this lesson.
    eta = forwards if po > 0 else backwards
    if eta is None:
        return None
    if not 0 < eta <= 1:
        raise ValueError("paper efficiency outside (0,1]")
    tm = t / ratio / eta if po > 0 else t * eta / ratio
    wm = ratio * w
    return tm, wm, tm * wm


def verify():
    paper_rows = ((F(6), F(2)), (F(-6), F(2)), (F(-3), F(-1)))
    hand = ((F(2), F(8), F(16)), (F(-3, 4), F(8), F(-6)), (F(-1), F(-4), F(4)))
    mapped = tuple(map_point(t, w, R, FORWARD, BACK) for t, w in paper_rows)
    assert mapped == hand
    for (t, w), (tm, wm, pm) in zip(paper_rows, mapped, strict=True):
        po = t * w
        independently_expected_power = po * (F(4, 3) if po > 0 else F(1, 2))
        assert pm == independently_expected_power and tm == independently_expected_power / wm
        assert pm - po >= 0
    assert map_point(F(6), F(0), R, FORWARD, BACK) is None
    assert map_point(F(6), F(2), R, None, BACK) is None
    assert map_point(F(-6), F(2), R, FORWARD, None) is None
    assert map_point(F(6), F(2), None, FORWARD, BACK) is None
    print("PASS: independent signed power and requirement tuples, forward/backdrive, unknown static or missing inputs")
    print("Purely synthetic. No actual motor, transmission design, limits, selection or operation.")


if __name__ == "__main__":
    verify()
