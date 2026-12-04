import unittest
from itertools import product
from model import booking, ceiling, stage

class TestCourse(unittest.TestCase):
    def test_expected_receipts(self):
        rows = booking()
        self.assertEqual(len(rows), 21)
        for name, actual, expected in rows:
            with self.subTest(name=name):
                self.assertEqual(actual, expected)

    def test_chain_bounds(self):
        for chain in product(("max", None, 2, 4), repeat=3):
            answers = {min((v if type(v) is int else n if v is None else 99)
                           for v,n in zip(chain, fill))
                       for fill in product((1, 3, 99), repeat=3)}
            status, upper = ceiling(chain, "wbps")
            self.assertEqual(upper, None if max(answers) == 99 else max(answers))
            self.assertEqual(status == "UNKNOWN", len(answers) > 1)
        for invalid in ((0,), (True,), (-1,), (1.0,), ("4",), ()):
            with self.assertRaises(ValueError):
                ceiling(invalid, "wbps")

    def test_conservation_without_rate_addition(self):
        ident = dict(boot="a", group="b", device="c", generation="d", schema="e")
        points = [{**ident, "t": t, "wbytes": v} for t,v in [(0,3),(250,4),(1250,6)]]
        pairs = list(zip(points, points[1:]))
        segments = [stage(a,b,"wbytes") for a,b in pairs]
        self.assertEqual(segments, [("OK",1,"4"),("OK",2,"2")])
        self.assertEqual(stage(points[0],points[-1],"wbytes"), ("OK",3,"12/5"))
        broken = dict(points[1], generation="")
        self.assertEqual(stage(points[0],broken,"wbytes")[0], "IDENTITY")

if __name__ == "__main__":
    unittest.main()
