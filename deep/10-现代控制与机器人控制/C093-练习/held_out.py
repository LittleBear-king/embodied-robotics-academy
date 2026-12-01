"""Fixed synthetic identification sessions. No hardware or external input."""
from dataclasses import dataclass, replace
from fractions import Fraction as Q
from math import sqrt
import sys
import unittest


@dataclass(frozen=True)
class Session:
    name: str
    acquisition: str
    artifact: str
    rows: tuple[tuple[int, int, int], ...]  # acceleration, speed, force


FIT = Session("fit", "run-01", "v1", ((1, 0, 3), (0, 1, 2), (1, 1, 5)))
HOLD = Session("hold", "run-02", "v1", ((2, -1, 5), (-1, 2, 0)))
OTHER = Session("other", "run-03", "v2", ((2, -1, 7), (-1, 2, 0)))
RANK = Session("rank", "run-04", "v1", ((1, 2, 7), (2, 4, 14)))


def measure(train, test, artifact):
    if not train or not test:
        raise ValueError("empty split")
    fit_parent = {s.acquisition for s in train}
    if fit_parent & {s.acquisition for s in test}:
        raise ValueError("split leakage")
    if any(s.artifact != artifact for s in (*train, *test)):
        raise ValueError("wrong artifact")
    data = [row for s in train for row in s.rows]
    aa = sum(a*a for a, v, y in data)
    av = sum(a*v for a, v, y in data)
    vv = sum(v*v for a, v, y in data)
    ay = sum(a*y for a, v, y in data)
    vy = sum(v*y for a, v, y in data)
    det = aa*vv-av*av
    if det == 0:
        raise ValueError("unidentifiable")
    def residuals(sessions):
        return tuple(tuple(Q(y)-m*a-b*v for a, v, y in s.rows) for s in sessions)
    m = Q(ay*vv-vy*av, det)
    b = Q(aa*vy-av*ay, det)
    return (m, b), residuals(train), residuals(test), det


class Tests(unittest.TestCase):
    def test_training_and_held_out_signed_error(self):
        theta, fit, hold, det = measure((FIT,), (HOLD,), "v1")
        self.assertEqual(theta, (3, 2))
        self.assertEqual(fit, ((0, 0, 0),))
        self.assertEqual(hold, ((1, -1),))
        self.assertEqual(det, 3)
        self.assertEqual(sqrt(sum(t*t for t in hold[0])/2), 1)

    def test_slicing_same_acquisition_is_leakage(self):
        with self.assertRaisesRegex(ValueError, "split leakage"):
            measure((FIT,), (replace(FIT, name="renamed", rows=((1, 1, 5),)),), "v1")

    def test_version_cannot_be_pooled_or_relabelled_by_caller(self):
        with self.assertRaisesRegex(ValueError, "wrong artifact"):
            measure((FIT,), (HOLD, OTHER), "v1")
        with self.assertRaisesRegex(ValueError, "wrong artifact"):
            measure((FIT,), (OTHER,), "v2")

    def test_rank_witness_identifies_combination_only(self):
        self.assertEqual([3*a+2*v for a, v, _ in RANK.rows],
                         [5*a+v for a, v, _ in RANK.rows])
        with self.assertRaisesRegex(ValueError, "unidentifiable"):
            measure((RANK,), (HOLD,), "v1")

    def test_near_collinearity_amplifies_one_unit(self):
        first = Session("stress", "run-05", "v1", ((100, 100, 500), (101, 100, 503)))
        second = replace(first, rows=((100, 100, 500), (101, 100, 504)))
        self.assertEqual(measure((first,), (HOLD,), "v1")[0], (3, 2))
        self.assertEqual(measure((second,), (HOLD,), "v1")[0], (4, 1))


if __name__ == "__main__":
    if "--demo" in sys.argv:
        theta, fit, hold, det = measure((FIT,), (HOLD,), "v1")
        print(f"theta={theta}, train residual={fit}, held-out residual={hold}, {det=}")
    else:
        unittest.main()
