"""Exact offline first-visit replay over fabricated trajectories."""
import json
import sys
import unittest
from fractions import Fraction as F
from itertools import product


def first(states, rewards, gamma):
    if not states or len(states) != len(rewards):
        raise ValueError("one reward per departure")
    early = {}
    for i, key in enumerate(states):
        early.setdefault(key, i)
    out, g = {}, F(0)
    for i in range(len(states) - 1, -1, -1):
        g = rewards[i] + gamma * g
        if early[states[i]] == i:
            out[states[i]] = (i, g)
    return out


def oracle(states, rewards, gamma):
    return {
        key: (i, sum((gamma ** j * v for j, v in enumerate(rewards[i:])), F(0)))
        for key in set(states) for i in (states.index(key),)
    }


DATA = (
    ("A", "terminal", "xyx", (2, -2, 8)),
    ("B", "terminal", "x", (0,)),
    ("C", "terminal", "z", (7,)),
    ("D", "collector_cut", "xx", (100, 100)),
)


def summarize(rows, gamma, algorithm=first):
    bins, excluded, identified = {}, {}, set()
    for key, end, states, rewards in rows:
        if key in identified:
            raise ValueError("duplicate episode identity")
        identified.add(key)
        if end == "collector_cut":
            excluded[key] = "unresolved_tail"
            continue
        if end != "terminal":
            raise ValueError("unknown end reason")
        for state, (i, g) in algorithm(states, rewards, gamma).items():
            bins.setdefault(state, []).append((key, i, g))
    return {
        "excluded": excluded,
        "states": {key: {"n": len(rows), "mean": str(sum(x[2] for x in rows) / len(rows)),
                          "witness": [(name, i, str(g)) for name, i, g in rows]}
                   for key, rows in bins.items()},
    }


def exhaustive():
    n = 0
    for k in range(1, 5):
        for ss, rr, gamma in product(product("xy", repeat=k),
                                     product((-2, 0, 3), repeat=k), (F(0), F(1, 2), F(1))):
            if first(ss, rr, gamma) != oracle(ss, rr, gamma):
                raise ValueError((ss, rr, gamma))
            n += 1
    return n


def latest(states, rewards, gamma):
    rev = {}
    g = F(0)
    for i in range(len(states) - 1, -1, -1):
        g = rewards[i] + gamma * g
        rev.setdefault(states[i], (i, g))
    return rev


def report():
    gamma = F(1, 2)
    return {"baseline": summarize(DATA, gamma), "oracle_comparisons": exhaustive(),
            "last_visit_mutant": summarize(DATA, gamma, latest)["states"]["x"]}


class Tests(unittest.TestCase):
    def test_reference(self):
        self.assertEqual(report()["baseline"]["states"]["x"],
                         {"n": 2, "mean": "3/2", "witness": [("A", 0, "3"), ("B", 0, "0")]})

    def test_last_bug(self):
        self.assertEqual(report()["last_visit_mutant"]["mean"], "4")
        self.assertEqual(report()["last_visit_mutant"]["witness"][0], ("A", 2, "8"))

    def test_cut_and_absent(self):
        r = summarize(DATA, F(1, 2))
        self.assertEqual(r["excluded"], {"D": "unresolved_tail"})
        self.assertEqual(r["states"]["z"]["n"], 1)
        self.assertEqual(r["states"]["x"]["n"], 2)

    def test_oracle(self):
        self.assertEqual(exhaustive(), 4662)

    def test_bad_episode(self):
        with self.assertRaises(ValueError):
            summarize(DATA + DATA[:1], F(1, 2))
        with self.assertRaises(ValueError):
            summarize((("Q", "unclassified", "x", (1,)),), F(1, 2))

    def test_length(self):
        with self.assertRaises(ValueError):
            first("xy", (1,), F(1, 2))


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(), ensure_ascii=False, sort_keys=True))
    else:
        unittest.main()
