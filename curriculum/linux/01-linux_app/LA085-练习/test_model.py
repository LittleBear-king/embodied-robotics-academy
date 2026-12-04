import itertools
import unittest
from model import assess, load


class LimitsTests(unittest.TestCase):
    def test_fixed(self):
        c = load()
        a, b = [assess(c["contract"], dict(c["baseline"], **d)) for d in c["modes"].values()]
        self.assertEqual(a, ("paper-pass", [], [], 8))
        self.assertEqual(b, ("reject", ["local", "behavior"], [], 10))

    def test_matrix(self):
        base = load()
        for local, chain, load_value, outcome in itertools.product(
            (6, 8, 12), ([], [6], [8, 10], [10, 14]), range(0, 16), ("allow", "deny", None)
        ):
            c = dict(base["contract"], stress=load_value)
            r = dict(base["baseline"], local=local, ancestors=chain, behavior=outcome)
            effective = max(q for q in range(15) if all(q <= limit for limit in (local, *chain)))
            failed = ["local"] if local != 8 else []
            missing = ["behavior"] if outcome is None else []
            if outcome is not None:
                declared_accepts = load_value in range(9)
                actual_accepts = all(load_value <= n for n in (local, *chain))
                if (outcome == "allow") != declared_accepts:
                    failed.append("behavior")
                if (outcome == "allow") != actual_accepts:
                    failed.append("inconsistent")
            expected = ("reject" if failed else "hold" if missing else "paper-pass", failed, missing, effective)
            self.assertEqual(assess(c, r), expected)

    def test_binding(self):
        d = load()
        b, c = d["baseline"], d["contract"]
        for patch, expected in [
            ({"generation": 6}, ("reject", ["generation"], [], None)),
            ({"generation": None}, ("hold", [], ["generation"], None)),
            ({"local": None}, ("hold", [], ["local"], None)),
            ({"ancestors": None}, ("hold", [], ["ancestors"], None)),
            ({"local": 12, "ancestors": [8]}, ("reject", ["local"], [], 8)),
            ({"resolved": 12}, ("reject", ["resolved"], [], 8)),
        ]:
            self.assertEqual(assess(c, dict(b, **patch)), expected)
