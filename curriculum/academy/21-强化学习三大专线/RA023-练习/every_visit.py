"""Offline every-visit Monte Carlo on artificial trajectories."""
from fractions import Fraction as F
from itertools import product
import json
import sys
import unittest


def batch(states, outgoing, gamma):
    if not states or len(states) != len(outgoing):
        raise ValueError("one reward per departure")
    returns = []
    total = F(0)
    for key, reward in zip(reversed(states), reversed(outgoing)):
        total = reward + gamma * total
        returns.append((key, total))
    return [(key, i, g) for i, (key, g) in enumerate(reversed(returns))]


def oracle(states, outgoing, gamma):
    return [(s, i, sum((r * gamma ** j for j, r in enumerate(outgoing[i:])), F(0)))
            for i, s in enumerate(states)]


DATA = (
    ("A", "terminal", "xyx", (2, -2, 8)),
    ("B", "terminal", "x", (0,)),
    ("C", "terminal", "z", (7,)),
    ("D", "collector_cut", "xx", (100, 100)),
)


def collect(rows, gamma):
    bins, excluded, seen = {}, {}, set()
    for ep, end, states, rewards in rows:
        if ep in seen:
            raise ValueError("duplicate episode identity")
        seen.add(ep)
        if end == "collector_cut":
            excluded[ep] = "unresolved_tail"
            continue
        if end != "terminal":
            raise ValueError("unknown end reason")
        for state, i, g in batch(states, rewards, gamma):
            bins.setdefault(state, {}).setdefault(ep, []).append((i, g))
    return bins, excluded


def x_view(groups):
    values = [g for rows in groups.values() for _, g in rows]
    return {"hits": len(groups), "visits": len(values),
            "every": str(sum(values) / len(values)),
            "first": str(sum(rows[0][1] for rows in groups.values()) / len(groups)),
            "equal_episode": str(sum(sum(g for _, g in rows) / len(rows)
                                     for rows in groups.values()) / len(groups)),
            "witness": [(ep, i, str(g)) for ep, rows in groups.items() for i, g in rows]}


def exhaustive():
    n = 0
    for k in range(1, 5):
        for ss, rr, gamma in product(product("xy", repeat=k),
                                     product((-2, 0, 3), repeat=k), (F(0), F(1, 2), F(1))):
            if batch(ss, rr, gamma) != oracle(ss, rr, gamma):
                raise ValueError((ss, rr, gamma))
            n += 1
    return n


def report():
    bins, excluded = collect(DATA, F(1, 2))
    return {"x": x_view(bins["x"]), "excluded": excluded,
            "other_states": {k: x_view(bins[k]) for k in ("y", "z")},
            "oracle_comparisons": exhaustive()}


class Tests(unittest.TestCase):
    def test_x_aggregation(self):
        self.assertEqual(report()["x"],
                         {"hits": 2, "visits": 3, "every": "11/3", "first": "3/2",
                          "equal_episode": "11/4",
                          "witness": [("A", 0, "3"), ("A", 2, "8"), ("B", 0, "0")]})

    def test_oracle(self):
        self.assertEqual(exhaustive(), 4662)

    def test_scope(self):
        got = report()
        self.assertEqual(got["excluded"], {"D": "unresolved_tail"})
        self.assertEqual(got["other_states"]["y"]["every"], "2")
        self.assertEqual(got["other_states"]["z"]["every"], "7")

    def test_no_visit_zero_visit(self):
        bins, _ = collect(DATA, F(1, 2))
        self.assertNotIn("C", bins["x"])
        self.assertEqual(bins["x"]["B"], [(0, F(0))])

    def test_bad_record(self):
        with self.assertRaises(ValueError):
            collect(DATA + DATA[:1], F(1, 2))
        with self.assertRaises(ValueError):
            collect((("E", "unknown", "x", (0,)),), F(1, 2))

    def test_bad_alignment(self):
        with self.assertRaises(ValueError):
            batch("xx", (1,), F(1, 2))


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(), sort_keys=True))
    else:
        unittest.main()
