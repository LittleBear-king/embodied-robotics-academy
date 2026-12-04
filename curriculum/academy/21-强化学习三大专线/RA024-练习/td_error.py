"""Exact offline TD arithmetic, artificial finite trajectories only."""
from fractions import Fraction as F
from itertools import product
import json
import sys
import unittest

PATH = "aba"
REWARDS = (2, -2, 8)
GAMMA = F(1, 2)
ALPHA = F(1, 2)
VALUES = {"a": F(4), "b": F(6)}


def target(values, next_state, reward, gamma, end):
    if end == "terminal":
        return F(reward)
    if end in ("continuing", "collector_cut"):
        if next_state not in values:
            raise ValueError("missing valid next state")
        return reward + gamma * values[next_state]
    raise ValueError("unknown end")


def trace(path, rewards, gamma, alpha, initial, online):
    if not path or len(path) != len(rewards):
        raise ValueError("invalid transition alignment")
    values, rows = initial.copy(), []
    for i, state in enumerate(path):
        stop = i == len(path) - 1
        ns = None if stop else path[i + 1]
        snapshot = values.copy()
        y = target(snapshot, ns, rewards[i], gamma, "terminal" if stop else "continuing")
        old, error = snapshot[state], y - snapshot[state]
        if online:
            values[state] = old + alpha * error
        rows.append((state, ns, old, y, error, values[state], snapshot))
    return rows, values


def verify(path, rewards, gamma, alpha, initial):
    agg = lambda xs: sum((gamma ** j * x for j, x in enumerate(xs)), F(0))
    online, _ = trace(path, rewards, gamma, alpha, initial, True)
    frozen, _ = trace(path, rewards, gamma, alpha, initial, False)
    for s in range(len(path)):
        mc = agg(rewards[s:])
        corrected = agg([r[4] for r in online[s:]]) + gamma * agg([
            online[i+1][6][path[i+1]] - online[i][6][path[i+1]]
            for i in range(s, len(path)-1)
        ])
        reference = mc - online[s][6][path[s]]
        if corrected != reference:
            raise ValueError((path, rewards, s, corrected, reference))
        if agg([r[4] for r in frozen[s:]]) != mc - initial[path[s]]:
            raise ValueError("frozen telescope broken")


def exhaustive():
    n = 0
    for k in range(1, 5):
        for ss, rr, gamma in product(product("ab", repeat=k),
                                     product((-2, 0, 3), repeat=k), (F(0), F(1, 2), F(1))):
            verify(ss, rr, gamma, ALPHA, VALUES)
            n += 1
    return n


def report():
    a, v = trace(PATH, REWARDS, GAMMA, ALPHA, VALUES, True)
    b, _ = trace(PATH, REWARDS, GAMMA, ALPHA, VALUES, False)
    return {"online_errors": [str(r[4]) for r in a], "online_final": dict(v),
            "frozen_errors": [str(r[4]) for r in b],
            "oracle_trajectories": exhaustive(),
            "boundary": {k: target(VALUES, "b", 2, GAMMA, k)
                         for k in ("terminal", "collector_cut")}}


class Tests(unittest.TestCase):
    def test_frozen(self):
        self.assertEqual(report()["frozen_errors"], ["1", "-6", "4"])

    def test_online(self):
        r = report()
        self.assertEqual(r["online_errors"], ["1", "-23/4", "7/2"])
        self.assertEqual(r["online_final"], {"a": F(25, 4), "b": F(25, 8)})

    def test_boundaries(self):
        self.assertEqual(report()["boundary"], {"terminal": F(2), "collector_cut": F(5)})
        with self.assertRaises(ValueError):
            target(VALUES, None, 2, GAMMA, "collector_cut")
        with self.assertRaises(ValueError):
            target(VALUES, "b", 2, GAMMA, "unknown")

    def test_direct_against_telescopes(self):
        self.assertEqual(exhaustive(), 4662)

    def test_naive_online_telescope_can_fail(self):
        a, _ = trace(PATH, REWARDS, GAMMA, ALPHA, VALUES, True)
        naive = sum((GAMMA ** j * r[4] for j, r in enumerate(a)), F(0))
        self.assertEqual(naive, F(-1))
        # A same-state update changes V used at the next snapshot.
        ss, rr = "aa", (2, 8)
        a, _ = trace(ss, rr, GAMMA, ALPHA, VALUES, True)
        naive = sum((GAMMA ** j * r[4] for j, r in enumerate(a)), F(0))
        self.assertEqual(a[0][4], F(0))
        ss, rr = "aa", (4, 8)
        a, _ = trace(ss, rr, GAMMA, ALPHA, VALUES, True)
        naive = sum((GAMMA ** j * r[4] for j, r in enumerate(a)), F(0))
        self.assertEqual(naive, F(7, 2))
        self.assertNotEqual(naive, 4)
        verify(ss, rr, GAMMA, ALPHA, VALUES)

    def test_bad_alignment(self):
        with self.assertRaises(ValueError):
            trace("aa", (1,), GAMMA, ALPHA, VALUES, True)


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(), sort_keys=True, default=str))
    else:
        unittest.main()
