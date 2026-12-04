import itertools
import unittest
from model import load, review


class ClockTests(unittest.TestCase):
    def test_fixed(self):
        d = load()
        self.assertEqual(
            [review(d["contract"], dict(d["baseline"], **p)) for p in d["modes"].values()],
            [("cpu-within", 10, 3, 7), ("cpu-over", 10, 8, 2)],
        )

    def test_tally_matrix(self):
        d = load()
        for a, b, i, j, civil in itertools.product(range(5), range(9), range(5), range(9), ([4, 1], [1, 4], [1, 1])):
            row = dict(d["baseline"], elapsed={"domain":"mono","ends":[a,b]}, cpu={"domain":"thread","ends":[i,j]}, civil=civil)
            e = len(range(a,b))
            cpu = len(range(i,j))
            if a > b:
                want = ("reversed-elapsed", None, None, None)
            elif i > j:
                want = ("reversed-cpu", None, None, None)
            elif cpu > e:
                want = ("inconsistent", None, None, None)
            else:
                want = ("cpu-within" if cpu in range(6) else "cpu-over", e, cpu, len(range(cpu, e)))
            self.assertEqual(review(d["contract"], row), want)

    def test_binding_and_domain(self):
        d = load()
        for delta, expected in [
            ({"thread":"paper-B"}, "wrong-binding"),
            ({"generation":2}, "wrong-binding"),
            ({"generation":None}, "missing-binding"),
            ({"cpu":None}, "missing-cpu"),
            ({"elapsed":{"domain":"civil","ends":[2,12]}}, "wrong-domain-elapsed"),
            ({"cpu":{"domain":"process","ends":[7,10]}}, "wrong-domain-cpu"),
        ]:
            self.assertEqual(review(d["contract"], dict(d["baseline"], **delta)), (expected, None, None, None))
