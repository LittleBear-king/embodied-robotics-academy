"""Read only this synthetic teaching bundle; execute no external code."""
from copy import deepcopy
from fractions import Fraction as Q
from pathlib import Path
import json
import sys
import unittest

ARTIFACT = Path(__file__).with_name("artifact.json")


def load():
    return json.loads(ARTIFACT.read_text(encoding="utf-8"))


def trajectory(a, x, k, scale, steps):
    states = [x]
    for _ in range(steps):
        measurement = scale*x
        x = a*x-k*measurement
        states.append(x)
    return tuple(states)


def review(doc):
    if (doc["identity"] != "SYNTHETIC-PUBLIC-BUNDLE-r1" or
            doc["metric"] != "sum(x[k]^2 for k=1..steps)" or
            doc["equation"] != "x[k+1] = a*x[k] - K*sensor_scale*x[k]"):
        raise ValueError("wrong paper artifact identity or convention")
    a, x0, k0, k1, beta = (Q(doc[key]) for key in
                            ("a", "initial", "base", "candidate", "budget"))
    rows = {}
    for name, raw in doc["cases"].items():
        states = [trajectory(a, x0, k, Q(raw), doc["steps"]) for k in (k0, k1)]
        base, candidate = (sum(x*x for x in path[1:]) for path in states)
        rows[name] = (base, candidate, candidate <= beta*base)
    outcomes = {item["id"]: tuple(k for k in item["cases"] if not rows[k][2])
                for item in doc["claims"]}
    return rows, outcomes


class Tests(unittest.TestCase):
    def test_nominal_geometric_oracle(self):
        rows, _ = review(load())
        self.assertEqual(rows["nominal"],
                         (Q(18132214321, 25600000000), Q(74356, 390625), True))

    def test_declared_shift_defeats_universal_claim(self):
        rows, outcomes = review(load())
        self.assertEqual(rows["declared-shift"],
                         (Q(1010101, 100000000), Q(658924981, 100000000), False))
        self.assertEqual(outcomes, {"P1": (), "P2": ("declared-shift",)})

    def test_first_last_and_measurement_role(self):
        self.assertEqual(trajectory(Q("9/10"), Q(1), Q("1/2"), Q(4), 4),
                         (1, Q("-11/10"), Q("121/100"), Q("-1331/1000"), Q("14641/10000")))

    def test_metric_and_version_not_silently_substituted(self):
        doc = load()
        for key, val in (("identity", "r2"), ("metric", "include-x0"), ("equation", "omit-scale")):
            changed = deepcopy(doc)
            changed[key] = val
            with self.assertRaises(ValueError):
                review(changed)

    def test_discarding_shift_is_not_a_valid_reproduction(self):
        altered = load()
        del altered["cases"]["declared-shift"]
        with self.assertRaises(KeyError):
            review(altered)


if __name__ == "__main__":
    if "--demo" in sys.argv:
        rows, outcomes = review(load())
        for key, (base, candidate, meets) in rows.items():
            print(key, f"{float(base):.9f}", f"{float(candidate):.9f}", meets)
        for claim, failures in outcomes.items():
            print(claim, "not reproduced" if failures else "reproduced", failures)
    else:
        unittest.main()
