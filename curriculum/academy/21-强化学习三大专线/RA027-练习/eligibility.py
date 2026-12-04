"""Offline eligibility-trace arithmetic for exact artificial episodes."""
from fractions import Fraction as F
from itertools import product
import json
import sys
import unittest

V = {"a": F(4), "b": F(6)}
G = L = A = F(1, 2)


def backward(states, rewards, gamma, lam, initial, *, replace=False, alpha=None):
    if not states or len(states) != len(rewards):
        raise ValueError("episode not aligned")
    traces = dict.fromkeys(initial, F(0))
    agg, values, frames = traces.copy(), initial.copy(), []
    for i, state in enumerate(states):
        nxt = values[states[i+1]] if i+1 < len(states) else F(0)
        error = rewards[i] + gamma*nxt - values[state]
        traces = {s: gamma*lam*x for s, x in traces.items()}
        traces[state] = F(1) if replace else traces[state]+1
        for s in traces:
            adj = error*traces[s]
            agg[s] += adj
            if alpha is not None:
                values[s] += alpha*adj
        frames.append((str(error), {s: str(x) for s, x in traces.items()}))
    return agg, values, frames


def forward(states, rewards, gamma, lam, initial):
    totals = dict.fromkeys(initial, F(0))
    for t, state in enumerate(states):
        remaining = len(states)-t
        weighted = F(0)
        for n in range(1, remaining+1):
            weight = (1-lam)*lam**(n-1) if n < remaining else lam**(n-1)
            g = sum((gamma**j * r for j, r in enumerate(rewards[t:t+n])), F(0))
            if n < remaining:
                g += gamma**n * initial[states[t+n]]
            weighted += weight*g
        totals[state] += weighted-initial[state]
    return totals


def exhaustive():
    n = 0
    for k in range(1, 5):
        for s, r, g, l in product(product("ab", repeat=k), product((-1, 0, 2), repeat=k),
                                   (F(0), F(1, 2), F(1)), (F(0), F(1, 2), F(1))):
            got = backward(s, r, g, l, V)[0]
            if got != forward(s, r, g, l, V):
                raise ValueError((s, r, g, l))
            n += 1
    return n


def report():
    s, r = "aba", (2, -2, 8)
    agg, val, frames = backward(s, r, G, L, V)
    online = backward("aa", (4, 8), G, L, V, alpha=A)[1]["a"]
    offline_a = V["a"] + A*forward("aa", (4, 8), G, L, V)["a"]
    return {"frozen": agg, "frames": frames,
            "replacing": backward(s, r, G, L, V, replace=True)[0],
            "zero_lambda": backward(s, r, G, F(0), V)[0],
            "one_lambda": backward(s, r, G, F(1), V)[0],
            "aa_online": online, "aa_frozen_write": offline_a,
            "oracle_comparisons": exhaustive()}


class Tests(unittest.TestCase):
    def test_reference(self):
        self.assertEqual(backward("aba", (2, -2, 8), G, L, V)[0],
                         {"a": F(15, 4), "b": F(-5)})

    def test_replacing_distinct(self):
        self.assertEqual(backward("aba", (2, -2, 8), G, L, V, replace=True)[0]["a"],
                         F(7, 2))

    def test_endpoints(self):
        self.assertEqual(backward("aba", (2, -2, 8), G, F(0), V)[0],
                         {"a": F(5), "b": F(-6)})
        self.assertEqual(backward("aba", (2, -2, 8), G, F(1), V)[0],
                         {"a": F(3), "b": F(-4)})

    def test_online_distinct(self):
        self.assertEqual(backward("aa", (4, 8), G, L, V, alpha=A)[1]["a"], F(55, 8))
        self.assertEqual(V["a"]+A*forward("aa", (4, 8), G, L, V)["a"], F(15, 2))

    def test_reset_and_validation(self):
        aa = backward("a", (2,), G, L, V)[0]
        bb = backward("b", (8,), G, L, V)[0]
        self.assertEqual((aa["a"], bb["a"]), (-2, 0))
        self.assertEqual(bb["a"] + G*L*2, F(1, 2))  # incorrect carried trace
        with self.assertRaises(ValueError):
            backward("aa", (1,), G, L, V)

    def test_independent(self):
        self.assertEqual(exhaustive(), 13986)


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(), sort_keys=True, default=str))
    else:
        unittest.main()
